"""Summarise the history of a repository."""

from model import Changes


PREVIEW_SIZE = 8


def project_activity(mirror, repo):
    """Read the latest integrations and the last manifest edit on the default branch."""
    repo.recent = mirror.log([repo.head], PREVIEW_SIZE, first_parent=True)
    edits = mirror.log([repo.head], 1, first_parent=True, path="manifest.yaml")
    if edits:
        repo.manifest_change = edits[0]
        repo.since_manifest = mirror.count_changes([repo.head, "^" + edits[0].sha])


def dependency_activity(mirror, repo):
    """Read the changes between the pin and the default branch."""
    if not repo.pin or not (repo.ahead or repo.behind):
        repo.recent = mirror.log([repo.head], PREVIEW_SIZE, first_parent=True)
        return
    repo.pinned = mirror.log([repo.pin], 1)[0]
    if repo.ahead:
        repo.unpinned = _changes(mirror, [repo.head, "^" + repo.pin])
    if repo.behind:
        repo.pin_only = _changes(mirror, [repo.pin, "^" + repo.head])


def _changes(mirror, tips):
    commits = mirror.log(tips, PREVIEW_SIZE + 1, first_parent=True)
    count = mirror.count_changes(tips) if len(commits) > PREVIEW_SIZE else len(commits)
    return Changes(commits[:PREVIEW_SIZE], count)
