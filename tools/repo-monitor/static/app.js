import {showRepositories} from "./repositories.js";
import {el, timeElement} from "./ui.js";

const view = document.getElementById("view");
const refreshButton = document.getElementById("refresh");
let state = null;
let loading = false;
let refreshQueued = false;
let timer;

function render() {
  if (!state?.snapshot) {
    const waiting = state?.busy || !state?.failure;
    view.replaceChildren(el("p", "empty", waiting ? "Fetching the manifest from origin…" : "Manifest unavailable."));
    return;
  }

  showRepositories(view, state.snapshot.repos);
}

function updateHeader(disconnected) {
  const snapshot = state?.snapshot;
  if (snapshot) {
    document.getElementById("project").textContent = snapshot.repos[0].name;
  }
  refreshButton.disabled = Boolean(state?.busy) && !disconnected;
  refreshButton.classList.toggle("busy", refreshButton.disabled);
  refreshButton.querySelector("span").textContent = refreshButton.disabled ? "Refreshing…" : "Refresh";

  const notice = document.getElementById("notice");
  notice.replaceChildren();
  if (disconnected) notice.append("Cannot connect to the monitor.");
  else if (state?.failure) notice.append("Refresh failed at ", timeElement(state.failure.at), ". ", state.failure.message);
  if (notice.hasChildNodes() && snapshot) notice.append(" Showing data from the last successful refresh.");
  notice.hidden = !notice.hasChildNodes();
}

async function sync(force = false) {
  if (loading) {
    if (force) refreshQueued = true;
    return;
  }
  loading = true;
  clearTimeout(timer);
  const previous = state;
  try {
    const response = await fetch(force ? "/api/refresh" : "/api/state", {method: force ? "POST" : "GET"});
    if (!response.ok) throw new Error();
    state = await response.json();
    updateHeader(false);
    if (!previous || previous.version !== state.version || !state.snapshot) render();
  } catch {
    updateHeader(true);
    if (!state?.snapshot) view.replaceChildren();
  } finally {
    loading = false;
    if (refreshQueued) {
      refreshQueued = false;
      sync(true);
    } else if (!document.hidden) timer = setTimeout(sync, state?.busy ? 1000 : 15000);
  }
}

refreshButton.addEventListener("click", () => sync(true));
document.querySelector(".skip").addEventListener("click", (event) => {
  event.preventDefault();
  document.getElementById("content").focus();
});
document.addEventListener("visibilitychange", () => {
  clearTimeout(timer);
  if (!document.hidden) sync();
});
render();
sync();
