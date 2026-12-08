"""Regression tests for the origin-only baseline and incomplete remote reads."""

import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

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


class Manifest(unittest.TestCase):
    def test_numeric_revision_is_literal(self):
        contents = "manifest: {projects: [{name: dep, url: 'https://github.com/fixture/dep', revision: 0123456}]}"
        self.assertEqual(manifest.dependencies(contents, "root")[0].revision, "0123456")


class RemoteFailures(unittest.TestCase):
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
