"""Exercise the repository monitor with local Git and simulated GitHub data."""

from contextlib import closing, redirect_stderr, redirect_stdout
from dataclasses import replace
from http.client import HTTPConnection
import io
import json
import os
from pathlib import Path
import signal
import subprocess
from tempfile import TemporaryDirectory
from threading import Barrier, Event
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import urlencode

import collect
import github
import history
import manifest
import mirror
import monitor
import server
from model import Issue, Link, Project, Pull, ReadError, Repository, Review, Reviewer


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
    return history.page(mirror.Mirror(cache, repo.project), selected, number, repo.head)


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
        self.enterContext(patch.object(collect, "github_token", return_value=None))
        self.enterContext(patch.object(collect, "open_pulls", return_value=[]))
        self.enterContext(patch.object(collect, "open_issues", return_value=[]))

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

    def collect(self, show_manifest=None):
        return collect.collect(self.cache, self.root, show_manifest).repos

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
        everything = page(self.cache, dep, "all")
        self.assertEqual(next(item for item in dep.ranges if item.id == "all").tips[0], self.head)
        self.assertEqual(everything["unmerged"], [self.pin])
        self.assertEqual(page(self.cache, dep, "branch")["unmerged"], [])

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

    def test_http_history_and_polling_follow_the_served_snapshot(self):
        httpd = self.enterContext(server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler))
        httpd.assets = server.assets("terminal")
        service = httpd.monitor = monitor.Monitor(self.cache, self.root)
        service.refresh()

        def get(path, status=200):
            with closing(HTTPConnection(*httpd.server_address, timeout=5)) as connection:
                connection.request("GET", path)
                httpd.handle_request()
                response = connection.getresponse()
                self.assertEqual(response.status, status)
                return response.read()

        self.assertIn(b"href=\"style.css\"", get("/"))
        self.assertIn(b"IBM Plex Mono", get("/style.css"))
        state = json.loads(get("/api/state"))
        self.assertNotIn("snapshot", json.loads(get("/api/state?" + urlencode({"since": state["snapshot"]["checked_at"]}))))
        path = "/api/history?repo=dep&range=unpinned&version=" + str(state["version"])
        self.assertEqual([entry["sha"] for entry in json.loads(get(path))["commits"]], [self.head])
        self.assertEqual(json.loads(get(path + "&changes_from=1")), {"commits": [], "more": False})
        with redirect_stderr(io.StringIO()):
            get(path + "&changes_from=-1", 400)
            get(path + "&merge_at=HEAD", 400)
            get(path + "&merge_at=0&changes_from=0", 400)
            get(path + "&merge_at=0", 422)
        service.refresh()
        with redirect_stderr(io.StringIO()):
            get("/api/history?repo=dep&range=HEAD~1&version=" + str(service.version), 400)
            self.assertIn("error", json.loads(get(path, 409)))
            get(path + "&changes_from=1", 409)

    def test_expanding_changes_keeps_merges_and_their_children_separate(self):
        git(self.remote, "switch", "-c", "topic")
        child = commit(self.remote, "Implement feature")
        git(self.remote, "switch", "release")
        git(self.remote, "merge", "--no-ff", "-m", "Merge feature", "topic")
        merge = git(self.remote, "rev-parse", "HEAD")
        head = commit(self.remote, "Latest change")
        with patch.object(history, "PREVIEW_SIZE", 1):
            root, _ = self.collect()
        self.assertEqual(shas(root.recent), [head])
        self.assertEqual(root.since_manifest, 2)
        selected = next(item for item in root.ranges if item.id == "since-manifest")
        cache = mirror.Mirror(self.cache, root.project)
        with patch.object(history, "PAGE_SIZE", 1):
            first = history.page(cache, selected, 0, head, changes_from=0)
            self.assertEqual((shas(first["commits"]), first["more"]), ([head], True))
            second = history.page(cache, selected, 0, head, changes_from=1)
            self.assertEqual((shas(second["commits"]), second["more"]), ([merge], False))
            details = history.page(cache, selected, 0, head, merge_at=1)
            self.assertEqual(shas(details["commits"]), [child])
        with self.assertRaises(ReadError):
            history.page(cache, selected, 0, head, merge_at=2)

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

    def test_graph_keeps_the_default_first_parent_line_in_filtered_histories(self):
        git(self.dep, "switch", "-c", "feature")
        feature = commit(self.dep, "merged work")
        git(self.dep, "switch", "-c", "follow-up", "feature")
        follow_up = commit(self.dep, "unmerged work")
        git(self.dep, "switch", "integration")
        git(self.dep, "merge", "--no-ff", "-m", "merge feature", "feature")
        _, dep = self.collect()

        with patch.object(history, "PAGE_SIZE", 1):
            first = page(self.cache, dep, "branch:follow-up")
            self.assertEqual(first["unmerged"], [follow_up])
            self.assertEqual(first["main"], self.head)
            self.assertEqual(first["next"], feature)
            self.assertEqual(first["main_parents"], [])
            self.assertEqual(page(self.cache, dep, "branch:follow-up", 1)["main_parents"], [self.head])
            self.assertEqual(page(self.cache, dep, "branch:feature")["main"], self.head)
            everything = page(self.cache, dep, "all")
            self.assertEqual(everything["main"], dep.head)
            self.assertEqual(everything["main_parents"], [self.head])
            self.assertTrue(page(self.cache, dep, "all", 1)["unmerged"])
            self.assertEqual(everything["next"], feature)

    def test_current_pin_and_isolated_issues_failure(self):
        path = self.remote / "manifest.yaml"
        path.write_text(path.read_text().replace(self.pin[:8], self.head[:8]))
        commit(self.remote, "Pin the current revision")
        with patch.object(collect, "open_issues", side_effect=ReadError("Issues unavailable.")):
            _, dep = self.collect()
        self.assertEqual((dep.status, dep.recent[0].sha), ("current", dep.pin))
        self.assertEqual((dep.issues, dep.errors, dep.pulls), (None, {"issues": "Issues unavailable."}, []))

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

    def test_branch_and_tag_targets_follow_origin_across_refreshes(self):
        git(self.remote, "tag", "stable")
        git(self.dep, "branch", "release/current")
        git(self.dep, "tag", "release/current")
        git(self.dep, "tag", "-a", "v1", "-m", "First release")
        git(self.dep, "tag", "deployed", self.pin)
        git(self.dep, "tag", "files", "HEAD^{tree}")
        main, dep = self.collect()
        self.assertEqual(main.tags, {"stable": self.manifest_commit})
        self.assertEqual(dep.branches, {"integration": self.head, "release/current": self.head, "deployment": self.pin})
        self.assertEqual(dep.tags, {"release/current": self.head, "v1": self.head, "deployed": self.pin})

        git(self.dep, "tag", "-d", "deployed")
        git(self.dep, "tag", "-f", "release/current", self.pin)
        _, updated = self.collect()
        self.assertEqual(updated.tags, {"release/current": self.pin, "v1": self.head})
        self.assertEqual(updated.branches, dep.branches)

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

    def test_fetch_prefers_https_and_recovers_over_ssh(self):
        project = Project("dep", "git@github.com:fixture/dep.git", self.pin)
        real_git = mirror.git
        rewrites = {
            "GIT_CONFIG_COUNT": "2",
            "GIT_CONFIG_KEY_1": f"url.{self.dep.parent.as_uri()}/.insteadOf",
            "GIT_CONFIG_VALUE_1": "git@github.com:fixture/",
        }

        def try_transport(directory, *args, error):
            if "fetch" in args:
                transport = "https"
                if f"remote.origin.url={project.url}" in args:
                    transport = "ssh-443" if any(" -p 443 " in arg for arg in args) else "ssh"
                attempts.append(transport)
                if transport != expected[-1]:
                    raise ReadError(error)
            return real_git(directory, *args, error=error)

        for expected in (["https"], ["https", "ssh"], ["https", "ssh", "ssh-443"]):
            with self.subTest(expected=expected):
                attempts = []
                head = commit(self.dep, "advance origin")
                with patch.dict(os.environ, rewrites), patch.object(mirror, "git", side_effect=try_transport):
                    repo = collect.inspect(self.cache, project)
                self.assertEqual(attempts, expected)
                self.assertEqual((repo.errors, repo.head, repo.pin), ({}, head, self.pin))

    def test_pull_requests_load_during_git_fetch_even_when_git_fails(self):
        both_started = Barrier(2, timeout=5)
        fetch = mirror.Mirror.fetch

        def dependency_fails(self):
            if self.project.revision is None:
                return fetch(self)
            both_started.wait()
            raise ReadError("Git unavailable.")

        def pulls(slug, token):
            if slug == "fixture/dep":
                both_started.wait()
                return [pull]
            return []

        pull = _pull()

        with (patch.object(mirror.Mirror, "fetch", autospec=True, side_effect=dependency_fails),
              patch.object(collect, "open_pulls", side_effect=pulls)):
            main, dep = self.collect()
        self.assertEqual((main.pulls, dep.pulls, dep.errors), ([], [pull], {"git": "Git unavailable."}))

    def test_slow_github_read_does_not_delay_or_mutate_initial_manifest(self):
        published = Event()
        shown = []

        def issues(slug, token):
            self.assertTrue(published.wait(5))
            return []

        def show_manifest(snapshot):
            shown.append(snapshot)
            published.set()

        with patch.object(collect, "open_issues", side_effect=issues):
            final = self.collect(show_manifest)
        preview, = shown
        self.assertTrue(preview.pending)
        self.assertIsNone(preview.repos[0].issues)
        self.assertEqual(preview.repos[1].unpinned, final[1].unpinned)
        self.assertEqual(final[0].issues, [])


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

    def test_issues_link_to_the_pull_requests_that_close_them(self):
        issue = Issue(2, "Bug", "", None, "2026-01-01", [], [], 0)
        pull = replace(_pull(), closes=[Link("Fixture/Dep", 2), Link("fixture/dep", 3)])
        repos = [Repository("root", "", None, slug="fixture/root", pulls=[pull], issues=[]),
                 Repository("dep", "", "main", slug="fixture/dep", pulls=[], issues=[issue])]
        collect.link_issues(repos)
        self.assertEqual((pull.closes, issue.pulls), ([Link("Fixture/Dep", 2)], [Link("fixture/root", 7)]))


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


class GitHubToken(unittest.TestCase):
    def setUp(self):
        self.env_file = Path(self.enterContext(TemporaryDirectory())) / ".env"
        self.enterContext(patch.object(github, "ENV_FILE", self.env_file))
        self.enterContext(patch.dict(os.environ, clear=True))
        self.gh = self.enterContext(patch.object(github.subprocess, "run"))
        self.gh.return_value.stdout = "from-cli\n"

    def test_reads_project_file_on_each_refresh_without_exporting_it(self):
        self.env_file.write_text('export GH_TOKEN="first" # comment\nOTHER=unused\n')
        self.assertEqual(github.github_token(), "first")
        self.assertNotIn("GH_TOKEN", os.environ)
        self.assertNotIn("OTHER", os.environ)
        self.env_file.write_text("GH_TOKEN=\nGITHUB_TOKEN=second\n")
        self.assertEqual(github.github_token(), "second")
        self.gh.assert_not_called()

    def test_process_environment_takes_priority_over_file(self):
        self.env_file.write_text("GH_TOKEN=from-file\n")
        os.environ["GITHUB_TOKEN"] = "from-shell"
        self.assertEqual(github.github_token(), "from-shell")
        os.environ["GH_TOKEN"] = "preferred"
        self.assertEqual(github.github_token(), "preferred")

    def test_missing_token_falls_back_to_cli_then_anonymous_access(self):
        self.assertEqual(github.github_token(), "from-cli")
        self.env_file.write_text("OTHER=unused\n")
        self.gh.side_effect = FileNotFoundError
        self.assertIsNone(github.github_token())


def _pull():
    return Pull(7, "Feature", "", None, "2026-01-01", draft=False, source="feature", head_sha="abc",
                       target="main", source_repo="fixture/root", source_branch="feature", requested=[], reviews=[], review="NONE",
                       checks=None, conflict=None, closes=[])


class GitHubReads(unittest.TestCase):
    def test_issues_exclude_pull_requests_and_include_assignment(self):
        issue = {"number": 7, "title": "Investigate", "user": None, "updated_at": "2026-01-01",
                 "labels": [{"name": "bug"}], "comments": 2, "assignees": [{"login": "dev"}]}
        with patch.object(github, "_request", side_effect=[([{"pull_request": {}}], True), ([issue], False)]):
            entry, = github.open_issues("fixture/root", None)
        self.assertEqual((entry.number, entry.assignees, entry.labels), (7, ["dev"], ["bug"]))

    def test_review_and_checks_are_independent_of_draft_state(self):
        team_url = "https://github.com/orgs/fixture/teams/team"
        review_url = "https://github.com/fixture/root/pull/7#pullrequestreview-1"
        pr = {"number": 7, "title": "Feature", "bodyText": "Details", "updatedAt": "2026-01-01",
              "author": None, "headRefName": "feature", "headRefOid": "abc", "headRepositoryOwner": None,
              "headRepository": {"nameWithOwner": "fixture/ROOT"}, "baseRefName": "main", "headRef": {"name": "feature"},
              "isDraft": True, "mergeable": "CONFLICTING", "reviewDecision": "APPROVED",
              "closingIssuesReferences": {"nodes": [{"number": 2, "repository": {"nameWithOwner": "fixture/dep"}}]},
              "reviewRequests": {"nodes": [{"requestedReviewer": {"slug": "team", "url": team_url}}]},
              "latestReviews": {"nodes": [{"author": {"login": "dev"}, "state": "APPROVED", "url": review_url}]},
              "commits": {"nodes": [{"commit": {"statusCheckRollup": {"state": "FAILURE"}}}]}}

        def result(nodes, more):
            page = {"nodes": nodes, "pageInfo": {"hasNextPage": more, "endCursor": "cursor"}}
            return {"data": {"repository": {"pullRequests": page}}}, False

        with patch.object(github, "_request", side_effect=[result([pr], True), result([], False)]) as fetch:
            row, = github.open_pulls("fixture/root", "test-token")
        self.assertEqual(fetch.call_args.args[3]["variables"]["after"], "cursor")
        self.assertEqual((row.draft, row.conflict, row.review), (True, True, "APPROVED"))
        self.assertEqual((row.source_branch, row.requested, row.checks),
                         ("feature", [Reviewer("team", True, team_url)], "FAILURE"))
        self.assertEqual(row.reviews, [Review("dev", "APPROVED", review_url)])
        self.assertEqual(row.closes, [Link("fixture/dep", 2)])
        self.assertEqual(row.source_repo, "fixture/ROOT")
        fork = dict(pr, headRepository={"nameWithOwner": "contributor/renamed"},
                    headRepositoryOwner={"login": "contributor"})
        row = github._graphql_pull(fork, "fixture/root")
        self.assertEqual((row.source, row.source_repo, row.source_branch),
                         ("contributor:feature", "contributor/renamed", "feature"))
        self.assertIsNone(github._graphql_pull(dict(fork, headRef=None), "fixture/root").source_repo)

    def test_rest_fork_links_require_an_existing_branch(self):
        item = {"number": 7, "title": "Feature", "draft": False, "updated_at": "2026-01-01",
                "user": None, "head": {"label": "dev:fix/issue#7", "sha": "abc", "ref": "fix/issue#7",
                                        "repo": {"full_name": "dev/fork"}}, "base": {"ref": "main"}}
        with (patch.object(github, "_rest_reviews", return_value=[]),
              patch.object(github, "_request", side_effect=[({}, False), ReadError("Not found")]) as fetch):
            row = github._rest_pull(item, "fixture/root", None)
            self.assertEqual(fetch.call_args.args[0], "https://api.github.com/repos/dev/fork/git/ref/heads/fix/issue%237")
            self.assertEqual((row.source_repo, row.source_branch), ("dev/fork", "fix/issue#7"))
            self.assertIsNone(github._rest_pull(item, "fixture/root", None).source_repo)
            item["head"]["repo"] = None
            self.assertIsNone(github._rest_pull(item, "fixture/root", None).source_repo)
            self.assertEqual(fetch.call_count, 2)

    def test_rest_distinguishes_reviewers_and_preserves_the_decisive_review(self):
        team = "https://github.com/orgs/fixture/teams/dev"
        user = "https://github.com/dev"
        url = "https://github.com/fixture/root/pull/7#pullrequestreview-1"
        item = {"number": 7, "title": "Feature", "draft": False, "updated_at": "2026-01-01",
                "user": None, "head": {"label": "fixture:topic", "sha": "abc", "ref": "topic",
                                        "repo": {"full_name": "fixture/root"}}, "base": {"ref": "main"},
                "requested_reviewers": [{"login": "dev", "html_url": user}],
                "requested_teams": [{"slug": "dev", "html_url": team}]}
        reviews = [{"state": "APPROVED", "user": {"login": "other"}, "html_url": url},
                   {"state": "COMMENTED", "user": {"login": "other"}}]
        with patch.object(github, "_items", return_value=reviews):
            pr = github._rest_pull(item, "fixture/root", None)
        self.assertEqual(pr.requested, [Reviewer("dev", False, user), Reviewer("dev", True, team)])
        self.assertEqual(pr.reviews, [Review("other", "APPROVED", url)])

    def test_failed_review_read_is_distinct_from_no_reviews(self):
        with patch.object(github, "_items", side_effect=ReadError("Reviews unavailable.")):
            self.assertIsNone(github._rest_reviews("fixture/root", None, 1))
        entries = [{"state": state, "user": {"login": "dev"}} for state in ["CHANGES_REQUESTED", "APPROVED", "COMMENTED"]]
        with patch.object(github, "_items", return_value=entries):
            self.assertEqual(github._rest_reviews("fixture/root", None, 1), [Review("dev", "APPROVED")])
        self.assertEqual(github.review_state(None, None, []), "UNKNOWN")
        self.assertEqual(github.review_state(None, [], ["dev"]), "REQUESTED")

    def test_paged_pr_result_is_complete_or_unknown(self):
        def response(number, more):
            item = {"number": number, "title": "PR", "draft": False, "updated_at": "2020-01-01T00:00:00Z",
                    "user": None, "head": {"label": "fixture:topic", "sha": "abc", "ref": "topic",
                                          "repo": {"full_name": "fixture/root"}}, "base": {"ref": "main"}}
            body = io.BytesIO(json.dumps([item]).encode())
            body.headers = {"Link": '<next>; rel="next"'} if more else {}
            return body

        with (patch.object(github, "urlopen", side_effect=[response(2, True), response(1, False)]) as fetch,
              patch.object(github, "_rest_reviews", return_value=[])):
            pulls = github.open_pulls("fixture/root", None)
        self.assertEqual([(pr.number, pr.head_sha, pr.source_branch) for pr in pulls], [(2, "abc", "topic"), (1, "abc", "topic")])
        self.assertIn("page=2", fetch.call_args.args[0].full_url)

        denied = HTTPError("", 403, "", {"X-RateLimit-Remaining": "0"}, None)
        with (patch.object(github, "urlopen", side_effect=[response(2, True), denied]),
              patch.object(github, "_rest_reviews", return_value=[])):
            pulls, error = collect._read_github(github.open_pulls, Project("root", "https://github.com/fixture/root"), None)
        self.assertIsNone(pulls)
        self.assertIn("limit", error)


if __name__ == "__main__":
    unittest.main()
