import {commitDetails, commitTitle, pullLink} from "./details.js";
import {badge, button, clickableRow, el, githubUrl, link, plural, route, separator, timeElement} from "./dom.js";

const statuses = {
  unknown: ["Unknown", "warning", 1],
  diverged: ["Diverged", "warning", 0],
  "pin-ahead": ["Pin ahead", "warning", 0],
  outdated: ["New commits", "new", 0],
  current: ["Up to date", "current", 2],
};

function status(repo) {
  const [label, tone, rank] = statuses[repo.status ?? "unknown"];
  const count = repo.status === "outdated" && repo.unpinned?.count;
  return [count ? plural(count, "change") : label, tone, rank];
}

function panel(name, title, action, context) {
  const section = el("section", name, el("div", "panel-head", el("h2", "", title), context, action));
  section.setAttribute("box-", "square");
  return section;
}

function dependency(repo, selected) {
  const [label, tone] = status(repo);
  const name = el("span", "repo-label", el("strong", "", repo.name), repo.branch && el("span", "branch", repo.branch));
  const node = link(name, route("manifest", {repo: repo.name}), "dependency");
  node.title = [repo.name, repo.branch].filter(Boolean).join(" / ");
  node.append(el("span", "status " + tone, label));
  if (selected) node.setAttribute("aria-current", "true");
  return node;
}

function changeRow(repo, commit, marker) {
  const title = commitTitle(repo, commit);
  const row = el("li", "change", commit.pr && pullLink(repo, commit.pr), title,
    marker && badge(marker, "marker"), timeElement(commit.date));
  return clickableRow(row, title);
}

function changeList(repo, side) {
  const pinOnly = side === "pin-only";
  const changes = pinOnly ? repo.pin_only : repo.unpinned;
  const count = pinOnly ? repo.behind : repo.ahead;
  const title = pinOnly ? "Only in manifest" : count ? "Not in manifest" : "Recent changes";
  const context = el("span", "context", repo.name, repo.branch && el("span", "branch", " / " + repo.branch));
  const total = count ? el("span", "progress", plural(count, "commit")) : null;
  const section = panel("changes", title, total, context);
  const error = repo.errors.git || repo.errors.pin || repo.errors.activity;
  if (error) {
    section.append(el("p", "warning", error));
    return section;
  }
  if (repo.ahead && repo.behind) {
    const other = pinOnly ? "unpinned" : "pin-only";
    const toggle = button(pinOnly ? "Show branch changes" : "Show pin-only commits", "switch",
      () => section.replaceWith(changeList(repo, other)));
    section.append(el("div", "divergence", "Histories diverged. ", toggle));
  }
  const list = el("ol", "timeline");
  for (const commit of count ? changes.commits : repo.recent) {
    list.append(changeRow(repo, commit, commit.sha === repo.pin ? "Pinned" : null));
  }
  const earlier = count ? changes.count - changes.commits.length : 0;
  if (earlier > 0) {
    list.append(el("li", "more", plural(earlier, "earlier change")));
  }
  if (count && !pinOnly && !repo.behind) list.append(changeRow(repo, repo.pinned, "Pinned"));
  section.append(list);
  return section;
}

function projectActivity(root) {
  const section = panel("activity", "Recent on " + root.branch);
  if (root.errors.activity) {
    section.append(el("p", "warning", root.errors.activity));
    return section;
  }
  const list = el("ol");
  for (const commit of root.recent) {
    const marker = commit.sha === root.manifest_change?.sha ? "Manifest updated" : null;
    const row = changeRow(root, commit, marker);
    row.lastElementChild.before(el("span", "author", commit.author));
    list.append(row);
  }
  section.append(list);
  return section;
}

function manifestHeading(root) {
  const source = link("manifest.yaml", githubUrl(root, "/blob/" + root.head + "/manifest.yaml"), "source");
  const heading = el("div", "page-head manifest-head", el("h1", "", "Manifest"), source);
  if (root.manifest_change) {
    heading.append(el("span", "muted", "Last changed ", timeElement(root.manifest_change.date)));
  }
  const count = root.since_manifest;
  if (count != null) {
    const text = (count ? plural(count, "change") : "No changes") + " on " + root.branch + " since then";
    const since = el("span", "since" + (count ? "" : " muted"), text);
    heading.append(separator(), since);
  }
  return heading;
}

export function showManifest(view, {repos, selected}) {
  const [root, ...deps] = repos;
  deps.sort((a, b) => status(a)[2] - status(b)[2]);
  const repo = selected && selected !== root ? selected : deps[0];
  view.replaceChildren(manifestHeading(root));
  if (repo) {
    const current = deps.filter((item) => item.status === "current").length;
    const choices = panel("dependencies", "Dependencies", el("span", "progress", current + "/" + deps.length + " current"));
    choices.append(...deps.map((item) => dependency(item, item === repo)));
    const side = repo.ahead ? "unpinned" : repo.behind ? "pin-only" : "branch";
    view.append(el("div", "overview", choices, changeList(repo, side)));
  } else {
    view.append(el("p", "empty", "The manifest lists no dependencies."));
  }
  view.append(projectActivity(root));
}
