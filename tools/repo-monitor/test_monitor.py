"""Regression tests for the origin-only baseline and incomplete remote reads."""

import io
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

import github
import git_remote
import manifest
import monitor
import origins
from errors import ReadError


def git(path, *args):
    return subprocess.check_output(["git", "-C", str(path), *args], text=True,
                                   stderr=subprocess.PIPE).strip()


def commit(repo, subject):
    git(repo, "add", ".")
    git(repo, "commit", "-q", "--allow-empty", "-m", subject)
    return git(repo, "rev-parse", "HEAD")


def divergent_dependency(remotes):
    git(remotes, "init", "-q", "-b", "integration", "dep.git")
    dep = remotes / "dep.git"
    commit(dep, "base")
    git(dep, "switch", "-c", "deployment")
    pin = commit(dep, "pin only")
    git(dep, "switch", "integration")
    head = commit(dep, "origin only")
    return dep, pin, head


def stale_checkout(path, remotes, pin):
    git(remotes, "init", "-q", "-b", "release", "root.git")
    remote = remotes / "root.git"
    manifest_file = remote / "manifest.yaml"
    manifest_file.write_text("manifest: {projects: []}\n")
    commit(remote, "initial manifest")
    checkout = path / "checkout"
    git(path, "clone", "-q", "https://github.com/fixture/root.git", str(checkout))
    (checkout / "manifest.yaml").write_text("uncommitted local manifest")
    manifest_file.write_text(f"""manifest:
  projects:
    - name: dep
      url: https://github.com/fixture/dep.git
      revision: {pin[:8]}
""")
    return checkout, commit(remote, "pin dependency on origin")


class OriginHistory(unittest.TestCase):
    def setUp(self):
        path = Path(self.enterContext(TemporaryDirectory()))
        remotes = path / "remotes"
        remotes.mkdir()
        self.enterContext(patch.dict(os.environ, {
            "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_VALUE_0": "https://github.com/fixture/",
            "GIT_CONFIG_KEY_0": f"url.{remotes.as_uri()}/.insteadOf",
            "GIT_AUTHOR_NAME": "Fixture", "GIT_COMMITTER_NAME": "Fixture",
            "GIT_AUTHOR_EMAIL": "test@example.invalid", "GIT_COMMITTER_EMAIL": "test@example.invalid",
        }))
        self.enterContext(patch.object(monitor, "github_token", return_value=None))
        self.enterContext(patch.object(monitor, "open_pulls", return_value=[]))
        self.dep, self.pin, self.head = divergent_dependency(remotes)
        self.checkout, self.manifest_commit = stale_checkout(path, remotes, self.pin)
        self.cache = path / "cache"
        with patch.object(origins, "ROOT", self.checkout):
            self.root = origins.root_project()
        hook_env = {"GIT_DIR": str(self.checkout / ".git"), "GIT_WORK_TREE": str(self.checkout)}
        with patch.dict(os.environ, hook_env):
            self.main, self.row = monitor.collect(self.cache, self.root)["repos"]

    def test_manifest_and_pins_follow_origin(self):
        self.assertEqual((self.checkout / "manifest.yaml").read_text(), "uncommitted local manifest")
        self.assertNotEqual(git(self.checkout, "rev-parse", "origin/release"), self.manifest_commit)
        self.assertEqual((self.main["head"], self.main["branch"]), (self.manifest_commit, "release"))
        row = self.row
        self.assertEqual((row["pinSha"], row["head"], row["ahead"], row["behind"]), (self.pin, self.head, 1, 1))
        self.assertEqual(row["branch"], "integration")
        for scope, expected in (("delta", self.head), ("pin-delta", self.pin)):
            commits = origins.history(self.cache, row, scope, 0)["commits"]
            self.assertEqual([item["sha"] for item in commits], [expected])

    def test_history_after_merge_and_branch_rename(self):
        git(self.dep, "merge", "--no-ff", "-m", "merge deployed work", "deployment")
        git(self.dep, "branch", "-d", "deployment")
        git(self.dep, "branch", "-m", "next")
        _, updated = monitor.collect(self.cache, self.root)["repos"]
        self.assertEqual((updated["ahead"], updated["behind"]), (2, 0))
        self.assertEqual(list(updated["branches"]), ["next"])
        with patch.object(origins, "PAGE_SIZE", 1):
            first = origins.history(self.cache, updated, "all", 0)
            second = origins.history(self.cache, updated, "all", 1)
        self.assertTrue(first["more"])
        self.assertEqual(first["commits"][0]["parents"], [self.head, self.pin])
        self.assertNotEqual(first["commits"][0]["sha"], second["commits"][0]["sha"])
        previous = origins.history(self.cache, self.row, "head", 0)["commits"]
        self.assertEqual(previous[0]["sha"], self.head)

    def test_fetch_recovers_when_ssh_drops_after_head_lookup(self):
        project = manifest.Project("dep", "git@github.com:fixture/dep.git", self.pin)
        real_git = git_remote.git

        def drop_ssh_fetch(directory, *args, error):
            standard_ssh = f"remote.origin.url={project.url}" in args and not any(" -p 443 " in arg for arg in args)
            if "fetch" in args and standard_ssh:
                raise ReadError(error)
            return real_git(directory, *args, error=error)

        for https_access in (True, False):
            with self.subTest(https_access=https_access):
                head = commit(self.dep, "advance origin")
                https_root = self.dep.parent if https_access else self.cache / "inaccessible"
                rewrites = {
                    "GIT_CONFIG_COUNT": "2",
                    "GIT_CONFIG_KEY_0": f"url.{https_root.as_uri()}/.insteadOf",
                    "GIT_CONFIG_KEY_1": f"url.{self.dep.parent.as_uri()}/.insteadOf",
                    "GIT_CONFIG_VALUE_1": "git@github.com:fixture/",
                }
                with patch.dict(os.environ, rewrites), patch.object(git_remote, "git", side_effect=drop_ssh_fetch):
                    row = monitor.inspect_project(self.cache, project, None)
                self.assertIsNone(row["gitError"])
                self.assertEqual((row["head"], row["pinSha"]), (head, self.pin))


class Manifest(unittest.TestCase):
    def test_numeric_revision_is_literal(self):
        contents = "manifest: {projects: [{name: dep, url: 'https://github.com/fixture/dep', revision: 0123456}]}"
        self.assertEqual(manifest.dependencies(contents, "root")[0].revision, "0123456")


class RemoteFailures(unittest.TestCase):
    def test_paged_pr_result_is_complete_or_unknown(self):
        def page(number, more):
            item = {"number": number, "title": "PR", "draft": False, "updated_at": "2020-01-01T00:00:00Z",
                    "user": None, "head": {"label": "fixture:topic", "sha": "abc", "ref": "topic",
                                          "repo": {"full_name": "fixture/root"}}, "base": {"ref": "main"}}
            response = io.BytesIO(json.dumps([item]).encode())
            response.headers = {"Link": '<next>; rel="next"'} if more else {}
            return response

        with patch.object(github, "urlopen", side_effect=[page(2, True), page(1, False)]) as fetch:
            pulls = github.open_pulls("fixture/root", None)
            self.assertEqual([pr["number"] for pr in pulls], [2, 1])
            self.assertEqual((pulls[0]["headSha"], pulls[0]["originBranch"]), ("abc", "topic"))
            self.assertIn("page=2", fetch.call_args.args[0].full_url)

        denied = HTTPError("", 403, "", {"X-RateLimit-Remaining": "0"}, None)
        root = manifest.Project("root", "https://github.com/fixture/root")
        with patch.object(github, "urlopen", side_effect=[page(2, True), denied]):
            row = monitor.inspect_project(None, root, None, {"head": "abc"})
        self.assertIsNone(row["pulls"])
        self.assertIn("limit", row["prError"])

    def test_failed_manifest_refresh_preserves_dated_snapshot(self):
        service = monitor.Monitor(None, None)
        previous = {"checkedAt": "previous read", "repos": []}
        with patch.object(monitor, "collect", return_value=previous):
            service.refresh()
        with patch.object(monitor, "collect", side_effect=ReadError("origin unavailable")):
            service.refresh()
        self.assertIs(service.snapshot_at(1), previous)
        self.assertIsNone(service.snapshot_at(0))
        self.assertEqual(service.failure["message"], "origin unavailable")


if __name__ == "__main__":
    unittest.main()
