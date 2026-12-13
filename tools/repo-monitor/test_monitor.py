"""Exercise the repository monitor with local Git."""

from contextlib import closing, redirect_stderr, redirect_stdout
from http.client import HTTPConnection
import io
import json
import os
from pathlib import Path
import signal
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

import collect
import history
import manifest
import mirror
import monitor
import server
from model import Project, ReadError


def git(path, *args):
    return subprocess.check_output(["git", "-C", str(path), *args], text=True, stderr=subprocess.PIPE).strip()


def commit(repo, subject):
    git(repo, "add", ".")
    git(repo, "commit", "-q", "--allow-empty", "-m", subject)
    return git(repo, "rev-parse", "HEAD")


def page(cache, repo, range_id, number=0):
    selected = next((item for item in repo.ranges if item.id == range_id), None)
    if selected is None:
        raise ReadError("This history range is unavailable.")
    return history.page(mirror.Mirror(cache, repo.project), selected, number)


def shas(commits):
    return [item.sha for item in commits]


class OriginHistory(unittest.TestCase):
    """A dependency whose pin and default branch diverged, pinned from a stale checkout."""

    def setUp(self):
        path = Path(self.enterContext(TemporaryDirectory()))
        remotes = path / "remotes"
        remotes.mkdir()
        self.enterContext(patch.dict(os.environ, {
            "GIT_ALLOW_PROTOCOL": "file",
            "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_VALUE_0": "https://github.com/fixture/",
            "GIT_CONFIG_KEY_0": f"url.{remotes.as_uri()}/.insteadOf",
            "GIT_AUTHOR_NAME": "Fixture", "GIT_COMMITTER_NAME": "Fixture",
            "GIT_AUTHOR_EMAIL": "test@example.invalid", "GIT_COMMITTER_EMAIL": "test@example.invalid",
        }))

        git(remotes, "init", "-q", "-b", "integration", "dep.git")
        self.dep = remotes / "dep.git"
        commit(self.dep, "base")
        git(self.dep, "switch", "-c", "deployment")
        self.pin = commit(self.dep, "pin only")
        git(self.dep, "switch", "integration")
        self.head = commit(self.dep, "origin only")

        git(remotes, "init", "-q", "-b", "release", "root.git")
        self.remote = remotes / "root.git"
        git(self.remote, "config", "uploadpack.allowFilter", "true")
        (self.remote / "manifest.yaml").write_text("manifest: {projects: []}\n")
        commit(self.remote, "initial manifest")
        self.checkout = path / "checkout"
        git(path, "clone", "-q", "https://github.com/fixture/root.git", str(self.checkout))
        (self.checkout / "manifest.yaml").write_text("uncommitted local manifest")
        (self.remote / "manifest.yaml").write_text(f"""manifest:
  projects:
    - name: dep
      url: https://github.com/fixture/dep.git
      revision: {self.pin[:8]}
""")
        self.manifest_commit = commit(self.remote, "pin dependency on origin")

        self.cache = path / "cache"
        self.root = manifest.root_project(self.checkout)
        hook_env = {"GIT_DIR": str(self.checkout / ".git"), "GIT_WORK_TREE": str(self.checkout)}
        with patch.dict(os.environ, hook_env):
            self.main, self.dep_repo = self.collect()

    def collect(self):
        return collect.collect(self.cache, self.root).repos

    def test_manifest_and_pins_follow_origin(self):
        self.assertEqual((self.checkout / "manifest.yaml").read_text(), "uncommitted local manifest")
        self.assertEqual((self.main.head, self.main.branch), (self.manifest_commit, "release"))
        dep = self.dep_repo
        self.assertEqual((dep.pin, dep.head, dep.ahead, dep.behind, dep.status),
                         (self.pin, self.head, 1, 1, "diverged"))
        self.assertEqual((dep.branch, dep.pinned.sha), ("integration", self.pin))
        for range_id, changes, expected in (("unpinned", dep.unpinned, self.head), ("pin-only", dep.pin_only, self.pin)):
            commits = page(self.cache, dep, range_id)["commits"]
            self.assertEqual(shas(commits), [expected])
            self.assertEqual((changes.count, changes.commits), (1, commits))

    def test_project_activity_separates_the_manifest_from_later_merges(self):
        git(self.remote, "switch", "-c", "topic")
        topic = commit(self.remote, "Add test notes")
        git(self.remote, "switch", "release")
        git(self.remote, "merge", "--no-ff", "-m",
            "Merge pull request #42 from fixture/topic\n\nDocument tests\n\nResults", "topic")
        merge = git(self.remote, "rev-parse", "HEAD")
        main, _ = self.collect()
        self.assertEqual((main.head, main.manifest_change.sha, main.since_manifest), (merge, self.manifest_commit, 1))
        latest = main.recent[0]
        self.assertEqual((latest.pr, latest.subject, latest.body, latest.author), (42, "Document tests", "Results", "Fixture"))
        self.assertEqual(shas(page(self.cache, main, "since-manifest")["commits"]), [merge, topic])
        self.assertEqual(page(self.cache, self.main, "since-manifest")["commits"], [])
        with self.assertRaises(ReadError):
            page(self.cache, self.dep_repo, "since-manifest")

    def test_first_parent_preview_groups_a_merge_without_hiding_graph_commits(self):
        git(self.dep, "switch", "-c", "topic")
        commit(self.dep, "one")
        commit(self.dep, "two")
        git(self.dep, "switch", "integration")
        git(self.dep, "merge", "--no-ff", "-m", "Merge pull request #7 from fixture/topic\n\nAdd sensor", "topic")
        with patch.object(history, "PREVIEW_SIZE", 1):
            _, dep = self.collect()
        self.assertEqual(dep.ahead, 4)
        self.assertEqual(([change.subject for change in dep.unpinned.commits], dep.unpinned.count), (["Add sensor"], 2))
        self.assertEqual(len(page(self.cache, dep, "unpinned")["commits"]), 4)
        introduced = page(self.cache, dep, "merge:" + dep.head)["commits"]
        self.assertEqual([item.subject for item in introduced], ["two", "one"])
        for range_id in ("merge:" + self.pin, "merge:--all", "merge:HEAD~1"):
            with self.assertRaises(ReadError):
                page(self.cache, dep, range_id)

    def test_http_history_and_polling_follow_the_served_snapshot(self):
        httpd = self.enterContext(server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler))
        httpd.assets = server.assets()
        service = httpd.monitor = monitor.Monitor(self.cache, self.root)
        service.refresh()

        def get(path, status=200):
            with closing(HTTPConnection(*httpd.server_address, timeout=5)) as connection:
                connection.request("GET", path)
                httpd.handle_request()
                response = connection.getresponse()
                self.assertEqual(response.status, status)
                return response.read()

        self.assertIn(b"/styles/terminal.css", get("/"))
        self.assertIn(b"IBM Plex Mono", get("/styles/terminal.css"))
        state = json.loads(get("/api/state"))
        self.assertNotIn("snapshot", json.loads(get("/api/state?" + urlencode({"since": state["snapshot"]["checked_at"]}))))
        path = "/api/history?repo=dep&range=unpinned&version=" + str(state["version"])
        self.assertEqual([entry["sha"] for entry in json.loads(get(path))["commits"]], [self.head])
        service.refresh()
        with redirect_stderr(io.StringIO()):
            get("/api/history?repo=dep&range=HEAD~1&version=" + str(service.version), 400)
            self.assertIn("error", json.loads(get(path, 409)))

    def test_current_pin(self):
        path = self.remote / "manifest.yaml"
        path.write_text(path.read_text().replace(self.pin[:8], self.head[:8]))
        commit(self.remote, "Pin the current revision")
        _, dep = self.collect()
        self.assertEqual((dep.status, dep.recent[0].sha), ("current", self.head))

    def test_merge_and_branch_rename(self):
        git(self.dep, "merge", "--no-ff", "-m", "merge deployed work", "deployment")
        git(self.dep, "branch", "-d", "deployment")
        git(self.dep, "branch", "-m", "next")
        _, updated = self.collect()
        self.assertEqual((updated.ahead, updated.behind, list(updated.branches)), (2, 0, ["next"]))
        with patch.object(history, "PAGE_SIZE", 1):
            first = page(self.cache, updated, "all", 0)
            second = page(self.cache, updated, "all", 1)
        self.assertTrue(first["more"])
        self.assertEqual(first["commits"][0].parents, [self.head, self.pin])
        self.assertNotEqual(first["commits"][0].sha, second["commits"][0].sha)
        self.assertEqual(page(self.cache, self.dep_repo, "branch")["commits"][0].sha, self.head)

    def test_default_branch_can_change_without_moving_any_commits(self):
        git(self.dep, "switch", "-c", "stable")
        _, updated = self.collect()
        self.assertEqual((updated.branch, updated.head), ("stable", self.head))
        self.assertIn("integration", updated.branches)
        self.assertNotIn("HEAD", updated.branches)

    def test_large_manifest_is_loaded_from_the_fetched_commit(self):
        (self.remote / "manifest.yaml").write_text("manifest: {projects: []}\n" + "# padding\n" * 150)
        head = commit(self.remote, "grow manifest beyond the blob filter")
        main, = self.collect()
        self.assertEqual(main.head, head)

    def test_fetch_without_remote_head_uses_explicit_lookup(self):
        git(self.dep, "switch", "deployment")
        read_origin = mirror.Mirror.read_origin

        def older_git(self, *args, error):
            args = [arg.replace("followRemoteHEAD=always", "followRemoteHEAD=never") for arg in args]
            return read_origin(self, *args, error=error)

        project = Project("dep", "https://github.com/fixture/dep.git", self.pin)
        with patch.object(mirror.Mirror, "read_origin", autospec=True, side_effect=older_git):
            refs = mirror.Mirror(self.cache, project).fetch()
        self.assertEqual((refs.branch, refs.head), ("deployment", self.pin))


class Snapshots(unittest.TestCase):
    def test_failed_refresh_preserves_dated_snapshot(self):
        service = monitor.Monitor(None, None)
        previous = object()
        with patch.object(monitor, "collect", return_value=previous):
            service.refresh()
        with patch.object(monitor, "collect", side_effect=ReadError("origin unavailable")), redirect_stderr(io.StringIO()):
            service.refresh()
        self.assertIs(service.snapshot_at(1), previous)
        self.assertIsNone(service.snapshot_at(0))
        self.assertEqual(service.failure["message"], "origin unavailable")


class ServerShutdown(unittest.TestCase):
    def test_forwarded_interrupt_cannot_abort_cache_cleanup(self):
        def unexpected_interrupt(*args):
            self.fail("The second interrupt reached the cleanup code")

        previous = signal.signal(signal.SIGINT, unexpected_interrupt)
        self.addCleanup(signal.signal, signal.SIGINT, previous)
        with (patch("sys.argv", ["repo-monitor", "--port", "0"]), redirect_stdout(io.StringIO()),
              patch.object(server, "root_project"), patch.object(server, "Monitor") as service,
              patch.object(server.ThreadingHTTPServer, "serve_forever", side_effect=KeyboardInterrupt)):
            join = service.return_value.worker.join
            join.side_effect = lambda: signal.raise_signal(signal.SIGINT)
            server.main()
        join.assert_called_once()
        self.assertFalse(service.call_args.args[0].exists())


class Manifest(unittest.TestCase):
    def test_numeric_revision_is_literal(self):
        contents = "manifest: {projects: [{name: dep, url: 'https://github.com/fixture/dep', revision: 0123456}]}"
        self.assertEqual(manifest.dependencies(contents, "root")[0].revision, "0123456")


if __name__ == "__main__":
    unittest.main()
