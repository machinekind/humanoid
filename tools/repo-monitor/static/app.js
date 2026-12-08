import {showHistory} from "./history.js";
import {pullTotal, showPulls} from "./pulls.js";
import {showRepositories} from "./repositories.js";
import {el, link, timeElement} from "./ui.js";

const view = document.getElementById("view");
const refreshButton = document.getElementById("refresh");
let state = null;
let loading = false;
let refreshQueued = false;
let timer;

function render() {
  const [name, query] = location.hash.slice(1).split("?");
  const params = new URLSearchParams(query);
  const section = name === "pr" || name === "history" ? name : "repositories";
  for (const item of document.querySelectorAll(".nav a")) {
    if (item.hash === "#" + section) item.setAttribute("aria-current", "page");
    else item.removeAttribute("aria-current");
  }
  if (!state?.snapshot) {
    const waiting = state?.busy || !state?.failure;
    view.replaceChildren(el("p", "empty", waiting ? "Fetching the manifest from origin…" : "Manifest unavailable."));
    return;
  }

  const repos = state.snapshot.repos;
  const selected = repos.find((repo) => repo.name === params.get("repo"));
  if (params.has("repo") && !selected) {
    view.replaceChildren(el("p", "warning", "This repository is missing from the current manifest. ",
      link("View repositories", "#repositories")));
    return;
  }
  if (name === "history") {
    showHistory(view, {repos, repo: selected || repos[0], params, version: state.version}, sync);
  } else if (name === "pr") {
    showPulls(view, repos, selected);
  } else {
    showRepositories(view, repos, name === "map");
  }
}

function updateHeader(disconnected) {
  const snapshot = state?.snapshot;
  if (snapshot) {
    document.getElementById("project").textContent = snapshot.repos[0].name;
    const nav = document.getElementById("nav-pulls");
    const count = nav.querySelector(".count");
    count.textContent = pullTotal(snapshot.repos);
    count.hidden = false;
    nav.title = snapshot.repos.some((repo) => repo.prError)
      ? "Partial list. Pull request data is unavailable for some repositories." : "Open pull requests";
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
window.addEventListener("hashchange", render);
document.addEventListener("visibilitychange", () => {
  clearTimeout(timer);
  if (!document.hidden) sync();
});
render();
sync();
