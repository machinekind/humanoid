"""Read origins through isolated bare mirrors."""

from hashlib import sha256
from itertools import batched
import os
import re
import subprocess

from model import Commit, ReadError, Refs


# A Git hook can pass its working repository to a child process.
REPOSITORY_ENV = {
    "GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_SHALLOW_FILE", "GIT_NAMESPACE", "GIT_CONFIG",
}
SSH_OVER_PORT_443 = ("-c", "core.sshCommand=ssh -o Hostname=ssh.github.com -p 443 "
                     "-o HostKeyAlias=github.com -o BatchMode=yes -o ConnectTimeout=10")


def git(directory, *args, error):
    env = {key: value for key, value in os.environ.items() if key not in REPOSITORY_ENV}
    env.update(GIT_TERMINAL_PROMPT="0", GIT_NO_REPLACE_OBJECTS="1")
    try:
        result = subprocess.run(
            ["git", "-C", str(directory), *args], capture_output=True,
            env=env, stdin=subprocess.DEVNULL, start_new_session=True, timeout=90, check=True,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise ReadError(error) from exc
    return result.stdout.decode("utf-8", errors="replace")


def _commit(sha, parents, date, author, subject, body):
    # GitHub keeps a merged pull request's title in the merge body and
    # appends the number to a squashed one.
    body = body.strip()
    pr = None
    if merge := re.fullmatch(r"Merge pull request #(\d+) from .+", subject):
        pr = int(merge[1])
        if body:
            subject, _, body = body.partition("\n")
    elif squash := re.search(r" \(#(\d+)\)$", subject):
        pr = int(squash[1])
        subject = subject[:squash.start()]
    return Commit(sha, parents.split(), date, author, subject, body.strip()[:4000], pr)


class Mirror:
    """A bare partial clone of one manifest entry's origin."""

    def __init__(self, cache, project):
        self.project = project
        # Distinct manifest entries may pin the same upstream at different revisions.
        self.path = cache / project.slug / sha256(project.name.encode()).hexdigest()

    def run(self, *args, error):
        return git(self.path, *args, error=error)

    def read_origin(self, *args, error):
        *fallbacks, last = self._origins()
        for origin in fallbacks:
            try:
                return self.run(*origin, *args, error=error)
            except ReadError:
                pass
        return self.run(*last, *args, error=error)

    def _origins(self):
        # Lazy fetches in a partial clone inherit the origin of the command.
        url = self.project.url
        origin = ("-c", f"remote.origin.url={url}")
        if url.startswith("https://"):
            return [origin]
        # HTTPS avoids an SSH handshake for each read when it has access.
        # Private origins use SSH, also over port 443 when port 22 is blocked.
        https = ("-c", f"remote.origin.url=https://github.com/{self.project.slug}.git")
        return [https, origin, origin + SSH_OVER_PORT_443]

    def fetch(self):
        if not (self.path / "HEAD").exists():
            self.path.mkdir(parents=True, exist_ok=True)
            self.run("init", "--bare", "--quiet", error="Could not create the Git cache.")
        # Only trust a default branch advertised by this fetch.
        self.run("update-ref", "--no-deref", "-d", "refs/remotes/origin/HEAD",
                 error="Could not clear the cached default branch.")
        # The project's fetch includes small manifests. Git lazily reads larger ones.
        self.read_origin(
            "-c", "remote.origin.fetch=+refs/heads/*:refs/remotes/origin/*",
            "-c", "remote.origin.fetch=+refs/tags/*:refs/tags/*",
            "-c", "remote.origin.followRemoteHEAD=always",
            "fetch", "--atomic", "--prune", "--no-tags",
            "--filter=tree:0" if self.project.revision else "--filter=blob:limit=1024", "origin",
            error="Could not fetch history from origin.")
        listing = self.run(
            "for-each-ref", "--format=%(refname)%09%(symref:lstrip=3)%09%(objecttype)%09%(objectname)"
            "%09%(*objecttype)%09%(*objectname)", "refs/remotes/origin", "refs/tags",
            error="Could not read the refs on origin.")
        branches, tags, default = {}, {}, None
        for line in listing.splitlines():
            ref, target, kind, sha, peeled_kind, peeled_sha = line.split("\t")
            if ref.startswith("refs/tags/"):
                # Annotated tags have their own object ID. Follow it to the commit.
                if (peeled_kind or kind) == "commit":
                    tags[ref.removeprefix("refs/tags/")] = peeled_sha or sha
            elif not target:
                branches[ref.removeprefix("refs/remotes/origin/")] = sha
            elif ref == "refs/remotes/origin/HEAD":
                default = target
        # Git before 2.48 does not set origin/HEAD during a fetch.
        default = default or self._advertised_head()
        if default not in branches:
            raise ReadError("The default branch changed during the fetch. Refresh to try again.")
        return Refs(default, branches[default], branches, tags)

    def _advertised_head(self):
        advertised = self.read_origin("ls-remote", "--symref", "origin", "HEAD",
                                      error="Could not read HEAD from origin. Check Git access.")
        match = re.search(r"^ref: refs/heads/(.+)\tHEAD$", advertised, re.MULTILINE)
        if not match:
            raise ReadError("Origin has no default branch.")
        return match[1]

    def show(self, commit, path):
        return self.read_origin("show", f"{commit}:{path}",
                                error=f"Could not read {path} at the selected commit on origin.")

    def resolve(self, revision, refs):
        ref = _pin_ref(revision, refs)
        verify = ("rev-parse", "--verify", "--end-of-options", ref + "^{commit}")
        error = "Could not resolve the pinned revision on origin."
        try:
            return self.run(*verify, error=error).strip()
        except ReadError:
            # A manifest can keep a full SHA after its branch or tag is deleted.
            if not re.fullmatch(r"[0-9a-fA-F]{40}", ref):
                raise
        self.read_origin("fetch", "--no-tags", "--filter=tree:0", "origin", ref, error=error)
        return self.run(*verify, error=error).strip()

    def divergence(self, left, right):
        """Count the commits only in left and only in right."""
        counts = self.run("rev-list", "--left-right", "--count", f"{left}...{right}",
                          error="Could not compare the pinned revision with HEAD.")
        only_left, only_right = map(int, counts.split())
        return only_left, only_right

    def unmerged(self, tips, head):
        """List the commits reachable from tips that head does not contain."""
        return set(self.run("rev-list", *tips, "^" + head,
                            error="Could not compare the history with the default branch.").split())

    def next_merged(self, tips, skip, outside):
        """Look past unmerged work in the same order as the paged log."""
        rows = self.run("rev-list", "--topo-order", f"--skip={skip}", f"--max-count={len(outside) + 1}",
                        *tips, error="Could not trace the merged branch across pages.")
        return next((sha for sha in rows.splitlines() if sha not in outside), None)

    def mainline_tip(self, tips, head):
        """Find the newest first-parent commit of head reachable from the selected tips."""
        if head in tips:
            return head
        # Walk the default branch until it enters the selected history.
        # The last excluded commit's first parent is where the two meet.
        rows = self.run("rev-list", "--first-parent", "--parents", head, "--not", *tips,
                        error="Could not locate the default branch in this history.").splitlines()
        if not rows:
            return head
        _, *parents = rows[-1].split()
        return parents[0] if parents else None

    def mainline_parents(self, parents, head):
        """Identify off-page parents on the default branch's first-parent line."""
        if not parents:
            return []
        if len(parents) == 1:
            parent, = parents
            return [parent] if self.mainline_tip([parent], head) == parent else []
        history = self.run("rev-list", "--first-parent", head,
                           error="Could not identify parents on the default branch.")
        return [sha for sha in history.splitlines() if sha in parents]

    def count_changes(self, tips):
        """Count the commits on the first-parent line, where a merge is one change."""
        return int(self.run("rev-list", "--count", "--first-parent", *tips,
                            error="Could not count changes in the selected history."))

    def log(self, tips, limit, *, skip=0, first_parent=False, path=None):
        output = self.run(
            "log", "--topo-order", "--no-decorate", "--no-color", "--no-show-signature", "-z",
            "--format=%H%x00%P%x00%cI%x00%an%x00%s%x00%b", f"--skip={skip}", f"--max-count={limit}",
            *(["--first-parent"] if first_parent else []), *tips, "--", *([path] if path else []),
            error="Could not read commit history.")
        return [_commit(*fields) for fields in batched(output.split("\0")[:-1], 6, strict=True)]


def _pin_ref(revision, refs):
    if revision == "HEAD":
        return refs.head
    branch = revision.removeprefix("refs/heads/")
    if branch in refs.branches:
        return refs.branches[branch]
    if re.fullmatch(r"[0-9a-fA-F]{4,40}", revision):
        return revision
    return "refs/tags/" + revision.removeprefix("refs/tags/")
