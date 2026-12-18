import {readState} from "./api.js";
import {closeDetails, updateCommitRefs} from "./details.js";
import {el, githubUrl, link, timeElement} from "./dom.js";
import {showHistory} from "./history.js";
import {showManifest} from "./manifest.js";
import {showQueue} from "./queue.js";

const views = {
  manifest: showManifest,
  pr: (view, context) => showQueue(view, context, "pr"),
  issues: (view, context) => showQueue(view, context, "issues"),
  history: showHistory,
};
const view = document.getElementById("view");
const refresh = document.getElementById("refresh");
const checked = document.getElementById("checked");
const notice = document.getElementById("notice");
const nav = [...document.querySelectorAll("nav a")];
let state = null;
let current = null;
let loading = false;
let refreshQueued = false;
let timer;

for (const item of nav) {
  item.dataset.section = item.hash.slice(1);
  item.dataset.title = (item.querySelector(".full") || item).textContent.trim();
}

function currentRoute() {
  const [name, query] = location.hash.slice(1).split("?");
  return {section: name in views ? name : "manifest", params: new URLSearchParams(query)};
}

function show(message) {
  current?.destroy();
  current = null;
  view.replaceChildren(message);
}

function render(updated = false) {
  const {section, params} = currentRoute();
  const active = nav.find((item) => item.dataset.section === section);
  for (const item of nav) {
    if (item === active) item.setAttribute("aria-current", "page");
    else item.removeAttribute("aria-current");
  }
  const snapshot = state?.snapshot;
  if (!snapshot) {
    show(el("p", "empty", state?.failure ? "Manifest unavailable." : "Reading the manifest…"));
    return;
  }
  const repos = snapshot.repos;
  const selected = repos.find((repo) => repo.name === params.get("repo"));
  document.title = active.dataset.title + " · " + repos[0].name;
  if (params.has("repo") && !selected) {
    show(el("p", "warning", "Repository missing from this manifest. ", link("Clear selection", "#" + section, "text-link")));
    return;
  }
  const context = {repos, selected, params, version: state.version, pending: snapshot.pending,
    failure: state.failure, sync};
  if (updated && current?.update) {
    current.update(context);
  } else {
    current?.destroy();
    current = views[section](view, context);
  }
}

// A new snapshot replaces the view. Focus returns to the control with the same label.
function rerender() {
  updateCommitRefs(state.snapshot?.repos || []);
  const focus = view.contains(document.activeElement) && document.activeElement;
  const label = focus && focus.getAttribute("aria-label");
  render(true);
  if (!label || focus.isConnected) return;
  const next = view.querySelector('[aria-label="' + CSS.escape(label) + '"]');
  next?.focus({preventScroll: true});
  if (next?.type === "search") next.setSelectionRange(focus.selectionStart, focus.selectionEnd);
}

function showHeader(offline) {
  const snapshot = state?.snapshot;
  if (snapshot) {
    const [root] = snapshot.repos;
    const project = document.getElementById("project");
    project.textContent = root.name;
    project.href = githubUrl(root);
    project.title = "Open " + root.name + " on GitHub";
    for (const key of ["pulls", "issues"]) {
      const count = document.getElementById(key);
      const partial = snapshot.repos.some((repo) => repo[key] === null);
      const total = snapshot.repos.reduce((sum, repo) => sum + (repo[key]?.length || 0), 0);
      count.textContent = partial ? total ? total + "+" : "?" : total;
      count.title = partial ? "Some repositories are unavailable" : "";
      count.hidden = Boolean(snapshot.pending);
    }
  }
  const busy = Boolean(state?.busy) && !offline;
  refresh.disabled = busy;
  checked.classList.toggle("stale", offline || Boolean(state?.failure));
  if (offline) {
    checked.textContent = "Offline";
  } else if (busy) {
    checked.textContent = "Refreshing…";
  } else if (snapshot) {
    const minutes = Math.max(0, Math.floor((Date.now() - Date.parse(snapshot.checked_at)) / 60000));
    checked.textContent = minutes ? "Updated " + minutes + "m ago" : "Updated just now";
    checked.title = "Last successful refresh " + timeElement(snapshot.checked_at).title;
  } else {
    checked.textContent = "Unavailable";
  }
  notice.replaceChildren();
  if (offline) notice.append("Cannot connect to the monitor.");
  else if (state?.failure) notice.append("Refresh failed. ", state.failure.message);
  if (notice.hasChildNodes() && snapshot) notice.append(" Showing data from ", timeElement(snapshot.checked_at, true), ".");
  notice.hidden = !notice.hasChildNodes();
}

async function sync(force = false) {
  if (loading) {
    refreshQueued ||= force;
    return;
  }
  loading = true;
  clearTimeout(timer);
  const previous = state;
  try {
    state = await readState(previous, force);
  } catch {
    showHeader(true);
    if (!state?.snapshot) show("");
    return;
  } finally {
    loading = false;
    if (refreshQueued) {
      refreshQueued = false;
      sync(true);
    } else if (!document.hidden) {
      timer = setTimeout(sync, state?.busy ? 1000 : 15000);
    }
  }
  showHeader(false);
  const snapshot = state.snapshot;
  if (!previous || !snapshot || previous.snapshot?.checked_at !== snapshot.checked_at
      || (snapshot.pending && previous.failure?.at !== state.failure?.at)) {
    rerender();
  }
}

refresh.addEventListener("click", () => sync(true));
document.querySelector(".skip").addEventListener("click", (event) => {
  event.preventDefault();
  document.getElementById("content").focus();
});
window.addEventListener("hashchange", (event) => {
  const section = (url) => new URL(url).hash.split("?")[0] || "#manifest";
  closeDetails();
  render();
  if (section(event.oldURL) !== section(event.newURL)) window.scrollTo(0, 0);
});
document.addEventListener("visibilitychange", () => {
  clearTimeout(timer);
  if (!document.hidden) sync();
});
render();
sync();
