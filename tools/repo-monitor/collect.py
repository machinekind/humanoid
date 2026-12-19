"""Collect one snapshot of the manifest repositories from origin and GitHub."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import replace
from datetime import datetime, timezone

from github import github_token, open_issues, open_pulls
from history import dependency_activity, project_activity, ranges
from manifest import dependencies
from mirror import Mirror
from model import Link, ReadError, Repository, Snapshot


@contextmanager
def recorded(errors, key):
    """Keep a failed read as a message and let the remaining reads continue."""
    try:
        yield
    except ReadError as exc:
        errors[key] = str(exc)


def pin_status(repo):
    if not repo.pin:
        return "unknown"
    if repo.ahead and repo.behind:
        return "diverged"
    if repo.behind:
        return "pin-ahead"
    return "outdated" if repo.ahead else "current"


def inspect(cache, project, refs=None):
    repo = Repository(project.name, project.url, project.revision)
    with recorded(repo.errors, "git"):
        repo.slug = project.slug
        mirror = Mirror(cache, project)
        refs = refs or mirror.fetch()
        repo.branch, repo.head, repo.branches = refs.branch, refs.head, refs.branches
        repo.tags = refs.tags
    if not repo.head:
        return repo
    if project.revision:
        with recorded(repo.errors, "pin"):
            repo.pin = mirror.resolve(project.revision, refs)
            repo.behind, repo.ahead = mirror.divergence(repo.pin, repo.head)
        repo.status = pin_status(repo)
    with recorded(repo.errors, "activity"):
        if project.revision:
            dependency_activity(mirror, repo)
        else:
            project_activity(mirror, repo)
    repo.ranges = ranges(repo)
    return repo


def _read_github(read, project, token):
    try:
        return read(project.slug, token), None
    except ReadError as exc:
        return None, str(exc)


def _with_github(repo, pulls, issues):
    errors = dict(repo.errors)
    for key, (_, error) in (("pulls", pulls), ("issues", issues)):
        if error:
            errors[key] = error
    return replace(repo, pulls=pulls[0], issues=issues[0], errors=errors)


def link_issues(repos):
    """Keep the issues that open pull requests close and link them both ways."""
    issues = {(repo.slug.casefold(), issue.number): issue for repo in repos for issue in repo.issues or []}
    for repo in repos:
        for pull in repo.pulls or []:
            pull.closes = [link for link in pull.closes if (link.slug.casefold(), link.number) in issues]
            for link in pull.closes:
                issues[link.slug.casefold(), link.number].pulls.append(Link(repo.slug, pull.number))


def now():
    return datetime.now(timezone.utc).isoformat()


def collect(cache, root, show_manifest=None):
    """Read origin and GitHub in parallel. show_manifest receives the Git results first."""
    mirror = Mirror(cache, root)
    refs = mirror.fetch()
    projects = [root, *dependencies(mirror.show(refs.head, "manifest.yaml"), root.name)]
    with ThreadPoolExecutor(max_workers=5) as git_pool, ThreadPoolExecutor(max_workers=8) as api_pool:
        inspected = [git_pool.submit(inspect, cache, project, refs if project == root else None)
                     for project in projects]
        token = github_token()
        pulls = [api_pool.submit(_read_github, open_pulls, project, token) for project in projects]
        issues = [api_pool.submit(_read_github, open_issues, project, token) for project in projects]
        repos = [job.result() for job in inspected]
        if show_manifest and not all(job.done() for job in pulls + issues):
            show_manifest(Snapshot(now(), repos, pending=True))
        repos = [_with_github(repo, prs.result(), tickets.result())
                 for repo, prs, tickets in zip(repos, pulls, issues, strict=True)]
    link_issues(repos)
    return Snapshot(now(), repos)
