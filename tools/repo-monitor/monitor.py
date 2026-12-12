"""Collect repository snapshots and coordinate background refreshes."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import sys
from threading import Lock, Thread
from time import monotonic

from errors import ReadError
from github import github_token, open_pulls
from manifest import dependencies
from origins import compare_pin, manifest_at, sync_refs


INTERVAL = 600


def inspect_project(cache, project, token, refs=None):
    row = {
        "name": project.name, "revision": project.revision, "slug": None,
        "gitError": None, "pinError": None, "prError": None, "pulls": None,
    }
    try:
        slug = project.slug
    except ReadError as exc:
        row.update(gitError=str(exc), prError=str(exc))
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

    try:
        row["pulls"] = open_pulls(slug, token)
    except ReadError as exc:
        row["prError"] = str(exc)
    return row


def collect(cache, root):
    refs = sync_refs(cache, root)
    projects = dependencies(manifest_at(cache, root, refs["head"]), root.name)
    token = github_token()
    with ThreadPoolExecutor(max_workers=5) as pool:
        jobs = [pool.submit(inspect_project, cache, root, token, refs)]
        jobs.extend(pool.submit(inspect_project, cache, project, token) for project in projects)
        rows = [job.result() for job in jobs]
    return {"checkedAt": datetime.now(timezone.utc).isoformat(), "repos": rows}


class Monitor:
    def __init__(self, cache, root):
        self.cache = cache
        self.root = root
        self.lock = Lock()
        self.snapshot = None
        self.version = 0
        self.failure = None
        self.next_read = 0
        self.worker = None

    def snapshot_at(self, version):
        with self.lock:
            return self.snapshot if self.version == version else None

    def state(self, force=False):
        with self.lock:
            busy = self.worker is not None and self.worker.is_alive()
            if not busy and (force or monotonic() >= self.next_read):
                self.worker = Thread(target=self.refresh, daemon=True)
                self.worker.start()
                busy = True
            return {"snapshot": self.snapshot, "version": self.version, "busy": busy,
                    "failure": self.failure, "interval": INTERVAL}

    def refresh(self):
        snapshot, failure = None, None
        try:
            snapshot = collect(self.cache, self.root)
        except Exception as exc:
            message = str(exc) if isinstance(exc, ReadError) else "Unexpected error while reading repository data."
            failure = {"message": message, "at": datetime.now(timezone.utc).isoformat()}
            print(f"Refresh failed ({type(exc).__name__}): {message}", file=sys.stderr, flush=True)
        with self.lock:
            if snapshot is not None:
                self.snapshot = snapshot
                self.version += 1
            self.failure = failure
            self.next_read = monotonic() + INTERVAL
