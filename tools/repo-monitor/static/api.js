async function read(path, options) {
  const response = await fetch(path, options);
  const data = await response.json();
  if (!response.ok) throw Object.assign(new Error(data.error), {status: response.status});
  return data;
}

// The server omits a snapshot that has not changed since the given check.
export async function readState(previous, refresh = false) {
  if (refresh) return read("/api/refresh", {method: "POST"});
  const since = previous?.snapshot ? "?since=" + encodeURIComponent(previous.snapshot.checked_at) : "";
  const state = await read("/api/state" + since);
  return "snapshot" in state ? state : {...state, snapshot: previous.snapshot};
}
