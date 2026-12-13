"""Refresh snapshots in the background and keep the latest one."""

from datetime import datetime, timezone
import sys
from threading import Lock, Thread
from time import monotonic

from collect import collect
from model import ReadError


INTERVAL = 600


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
        """Start a refresh when one is due and describe the current snapshot."""
        with self.lock:
            busy = self.worker is not None and self.worker.is_alive()
            if not busy and (force or monotonic() >= self.next_read):
                self.worker = Thread(target=self.refresh, daemon=True)
                self.worker.start()
                busy = True
            return {"snapshot": self.snapshot, "version": self.version, "busy": busy, "failure": self.failure}

    def refresh(self):
        snapshot, failure = None, None
        try:
            snapshot = collect(self.cache, self.root, self._show_manifest)
        except Exception as exc:
            message = str(exc) if isinstance(exc, ReadError) else "Unexpected error while reading repository data."
            failure = {"message": message, "at": datetime.now(timezone.utc).isoformat()}
            print(f"Refresh failed ({type(exc).__name__}): {message}", file=sys.stderr, flush=True)
        with self.lock:
            if snapshot is not None:
                self._publish(snapshot)
            self.failure = failure
            self.next_read = monotonic() + INTERVAL

    def _show_manifest(self, snapshot):
        # The first refresh shows the manifest while GitHub is still read.
        # Later refreshes keep the last complete snapshot until they finish.
        with self.lock:
            if self.snapshot is None:
                self._publish(snapshot)

    def _publish(self, snapshot):
        self.snapshot = snapshot
        self.version += 1
