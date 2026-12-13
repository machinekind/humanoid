"""Collect one snapshot of the manifest repositories from origin."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime, timezone

from history import dependency_activity, project_activity, ranges
from manifest import dependencies
from mirror import Mirror
from model import ReadError, Repository, Snapshot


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


def now():
    return datetime.now(timezone.utc).isoformat()


def collect(cache, root):
    """Read the origins in parallel."""
    mirror = Mirror(cache, root)
    refs = mirror.fetch()
    projects = [root, *dependencies(mirror.show(refs.head, "manifest.yaml"), root.name)]
    with ThreadPoolExecutor(max_workers=5) as git_pool:
        inspected = [git_pool.submit(inspect, cache, project, refs if project == root else None)
                     for project in projects]
        repos = [job.result() for job in inspected]
    return Snapshot(now(), repos)
