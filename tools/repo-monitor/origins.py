"""Read Git refs and history using isolated bare repositories."""

from hashlib import sha256
from itertools import batched
import os
from pathlib import Path
import re
import subprocess

from errors import ReadError
from manifest import Project, github_slug


ROOT = Path(__file__).resolve().parents[2]
PAGE_SIZE = 40
# A Git hook can pass its working repository to a child process.
REPOSITORY_ENV = {
    "GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_SHALLOW_FILE", "GIT_NAMESPACE", "GIT_CONFIG",
}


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


def root_project():
    url = git(ROOT, "config", "--get", "remote.origin.url",
              error="No origin URL is configured for this project.").strip()
    return Project(github_slug(url).split("/")[1], url)


def _repo_directory(cache, slug, name):
    # Distinct manifest entries may pin the same upstream at different revisions.
    return cache / slug / sha256(name.encode()).hexdigest()


def _advertised_head(directory, url):
    git(directory, "config", "remote.origin.url", url, error="Could not set the origin URL.")
    return git(directory, "ls-remote", "--symref", "origin", "HEAD",
               error="Could not read HEAD from origin. Check Git access.")


def _default_branch(directory, project):
    try:
        advertised = _advertised_head(directory, project.url)
    except ReadError:
        # Public dependencies declared with SSH URLs may still be readable over HTTPS.
        if project.url.startswith("https://"):
            raise
        advertised = _advertised_head(directory, f"https://github.com/{project.slug}.git")
    match = re.search(r"^ref: refs/heads/(.+)\tHEAD$", advertised, re.MULTILINE)
    if not match:
        raise ReadError("Origin has no default branch.")
    return match[1]


def sync_refs(cache, project):
    directory = _repo_directory(cache, project.slug, project.name)
    directory.mkdir(parents=True, exist_ok=True)
    if not (directory / "HEAD").exists():
        git(directory, "init", "--bare", "--quiet", error="Could not create the Git cache.")
    branch = _default_branch(directory, project)
    git(directory, "fetch", "--atomic", "--prune", "--no-tags",
        "--filter=tree:0" if project.revision else "--filter=blob:none", "origin",
        "+refs/heads/*:refs/remotes/origin/*", "+refs/tags/*:refs/tags/*",
        error="Could not fetch history from origin.")
    refs = git(directory, "for-each-ref", "--format=%(refname:strip=3)%09%(objectname)%09%(symref)",
               "refs/remotes/origin", error="Could not read the branches on origin.")
    branches = {}
    for line in refs.splitlines():
        name, sha, symbolic = line.split("\t")
        if not symbolic:
            branches[name] = sha
    if branch not in branches:
        raise ReadError("The default branch changed during the fetch. Refresh to try again.")
    return {"branch": branch, "head": branches[branch], "branches": branches}


def manifest_at(cache, project, commit):
    directory = _repo_directory(cache, project.slug, project.name)
    return git(directory, "show", commit + ":manifest.yaml",
               error="Could not read manifest.yaml at the selected commit on origin.")


def _pin_ref(revision, refs):
    if revision == "HEAD":
        return refs["head"]
    branch = revision.removeprefix("refs/heads/")
    if branch in refs["branches"]:
        return refs["branches"][branch]
    if re.fullmatch(r"[a-fA-F0-9]{4,40}", revision):
        return revision
    return "refs/tags/" + revision.removeprefix("refs/tags/")


def compare_pin(cache, project, refs):
    directory = _repo_directory(cache, project.slug, project.name)
    ref = _pin_ref(project.revision, refs)
    verify = ("rev-parse", "--verify", "--end-of-options", ref + "^{commit}")
    message = "Could not resolve the pinned revision on origin."
    try:
        pin = git(directory, *verify, error=message).strip()
    except ReadError:
        # A manifest can keep a full SHA after its branch or tag is deleted.
        if not re.fullmatch(r"[a-fA-F0-9]{40}", ref):
            raise
        git(directory, "fetch", "--no-tags", "--filter=tree:0", "origin", ref, error=message)
        pin = git(directory, *verify, error=message).strip()
    counts = git(directory, "rev-list", "--left-right", "--count", pin + "..." + refs["head"],
                 error="Could not compare the pinned revision with HEAD.")
    behind, ahead = map(int, counts.split())
    return {"pinSha": pin, "ahead": ahead, "behind": behind}


def _history_tips(repo, scope):
    if not repo.get("head"):
        raise ReadError(repo["gitError"])
    head = repo["head"]
    if scope == "head":
        return [head]
    branches = repo["branches"]
    if scope == "all":
        return list(dict.fromkeys(branches.values()))
    branch = scope.removeprefix("branch:")
    if scope.startswith("branch:") and branch in branches:
        return [branches[branch]]
    if pin := repo.get("pinSha"):
        if scope == "pin":
            return [pin]
        if scope == "delta":
            return [head, "^" + pin]
        if scope == "pin-delta":
            return [pin, "^" + head]
    raise ReadError("This history range is unavailable.")


def history(cache, repo, scope, page):
    tips = _history_tips(repo, scope)
    directory = _repo_directory(cache, repo["slug"], repo["name"])
    log = git(directory, "log", "--topo-order", "--no-decorate", "--no-color", "--no-show-signature",
              "-z", "--format=%H%x00%P%x00%cI%x00%s", f"--skip={page * PAGE_SIZE}",
              f"--max-count={PAGE_SIZE + 1}", *tips, "--", error="Could not read the commit graph.")
    fields = log.split("\0")[:-1]
    commits = [
        {"sha": sha, "parents": parents.split(), "date": date, "subject": subject}
        for sha, parents, date, subject in batched(fields, 4, strict=True)
    ]
    return {"commits": commits[:PAGE_SIZE], "more": len(commits) > PAGE_SIZE, "pageSize": PAGE_SIZE}
