"""Summarise the history of a repository and name the ranges the browser can open."""

from model import Changes, Range, ReadError


PAGE_SIZE = 40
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


def ranges(repo):
    head, pin = repo.head, repo.pin
    found = [Range("branch", repo.branch, [head]),
             Range("all", "All branches", list(dict.fromkeys([head, *repo.branches.values()])))]
    if edit := repo.manifest_change:
        found.append(Range("since-manifest", "Since manifest edit", [head, "^" + edit.sha], (edit.sha, head)))
    if pin:
        found.append(Range("unpinned", "Not in manifest", [head, "^" + pin], (pin, head)))
        found.append(Range("pin", "Pinned history", [pin]))
    if repo.behind:
        found.append(Range("pin-only", "Only in manifest", [pin, "^" + head], (head, pin)))
    found += [Range("branch:" + name, name, [sha])
              for name, sha in sorted(repo.branches.items()) if name != repo.branch]
    # A merge shown in this snapshot opens the commits it brought in. The
    # browser only sends a range id, so no revision it supplies reaches Git.
    merges = {commit.sha: commit for commit in _shown(repo) if len(commit.parents) > 1}
    found.extend(merge_range(merge) for merge in merges.values())
    return found


def merge_range(merge):
    first, *merged = merge.parents
    label = (f"PR #{merge.pr} · " if merge.pr else "") + merge.subject
    return Range("merge:" + merge.sha, label, [*merged, "^" + first], (first, merge.sha), listed=False)


def _shown(repo):
    yield from repo.recent
    if repo.manifest_change:
        yield repo.manifest_change
    if repo.pinned:
        yield repo.pinned
    for changes in (repo.unpinned, repo.pin_only):
        if changes:
            yield from changes.commits


def page(mirror, selected, number, head, *, changes_from=None, merge_at=None):
    """Read one page of a range and the commits on it that head does not contain."""
    if changes_from is not None:
        changes = mirror.log(selected.tips, PAGE_SIZE + 1, skip=changes_from, first_parent=True)
        return {"commits": changes[:PAGE_SIZE], "more": len(changes) > PAGE_SIZE}
    if merge_at is not None:
        # Older changes are outside the snapshot preview. Resolve their position
        # in the same range without accepting revision names from the browser.
        changes = mirror.log(selected.tips, 1, skip=merge_at, first_parent=True)
        if not changes or len(changes[0].parents) < 2:
            raise ReadError("This change is not a merge.")
        selected = merge_range(changes[0])
    commits = mirror.log(selected.tips, PAGE_SIZE + 1, skip=number * PAGE_SIZE)
    shown = commits[:PAGE_SIZE]
    tips = [tip for tip in selected.tips if not tip.startswith("^")]
    outside = mirror.unmerged(tips, head)
    # A branch can start on an older mainline commit several pages below it.
    parents = {sha for commit in shown for sha in commit.parents}
    pending = parents - {commit.sha for commit in shown} - outside
    result = {"commits": shown, "more": len(commits) > PAGE_SIZE,
              "main_parents": mirror.mainline_parents(pending, head),
              "unmerged": [commit.sha for commit in shown if commit.sha in outside]}
    if number == 0:
        result["main"] = mirror.mainline_tip(tips, head)
    if result["more"]:
        # Unmerged work may fill several pages between a merge and its branch.
        following = commits[PAGE_SIZE].sha
        if following in outside and len(result["unmerged"]) < len(shown):
            following = mirror.next_merged(selected.tips, (number + 1) * PAGE_SIZE, outside)
        result["next"] = following
    return result
