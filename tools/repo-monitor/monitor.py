"""Collect repository snapshots from origin."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from errors import ReadError
from manifest import dependencies
from origins import compare_pin, manifest_at, sync_refs


def inspect_project(cache, project, refs=None):
    row = {
        "name": project.name, "revision": project.revision, "slug": None,
        "gitError": None, "pinError": None,
    }
    try:
        slug = project.slug
    except ReadError as exc:
        row["gitError"] = str(exc)
        return row

    row["slug"] = slug
    try:
        row.update(refs or sync_refs(cache, project))
    except ReadError as exc:
        row["gitError"] = str(exc)

    if project.revision and row.get("head"):
        try:
            row.update(compare_pin(cache, project, row))
        except ReadError as exc:
            row["pinError"] = str(exc)

    return row


def collect(cache, root):
    refs = sync_refs(cache, root)
    projects = dependencies(manifest_at(cache, root, refs["head"]), root.name)
    with ThreadPoolExecutor(max_workers=5) as pool:
        jobs = [pool.submit(inspect_project, cache, root, refs)]
        jobs.extend(pool.submit(inspect_project, cache, project) for project in projects)
        rows = [job.result() for job in jobs]
    return {"checkedAt": datetime.now(timezone.utc).isoformat(), "repos": rows}
