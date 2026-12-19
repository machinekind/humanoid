import {readHistory} from "./api.js";
import {commitDetails, commitTitle, pullLink, renderCommitRefs} from "./details.js";
import {badge, button, clickableRow, el, githubUrl, link, plural, route, timeElement} from "./dom.js";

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

function repositoryLink(repo) {
  const node = link("↗", githubUrl(repo), "repo-link");
  node.title = "Open " + repo.slug + " on GitHub";
  node.setAttribute("aria-label", node.title);
  return node;
}

function dependency(repo, selected) {
  const [label, tone] = status(repo);
  const name = el("span", "repo-label", el("strong", "", repo.name), repo.branch && el("span", "branch", repo.branch));
  const node = link(name, route("manifest", {repo: repo.name}), "dependency");
  node.title = [repo.name, repo.branch].filter(Boolean).join(" / ");
  node.append(el("span", "status " + tone, label));
  if (selected) node.setAttribute("aria-current", "true");
  return el("div", "dependency-row", repo.slug && repositoryLink(repo), node);
}

// A merge lists the commits it brought in. Each one opens with a way back.
async function previewMerge(repo, merge, version, position) {
  const article = commitDetails(repo, merge);
  if (merge.parents.length < 2) return;
  const preview = el("section", "merged", "Loading merged commits…");
  article.append(preview);
  try {
    const {commits, more} = position
      ? await readHistory(repo, position.range, version, {merge_at: position.index})
      : await readHistory(repo, "merge:" + merge.sha, version);
    if (!preview.isConnected) return;
    if (!commits.length) {
      preview.textContent = "The base branch already contained these commits.";
      return;
    }
    const summary = commits.length > 5
      ? link(more ? "First 5 merged commits" : "Merged commits · 5 of " + commits.length,
        githubUrl(repo, "/compare/" + merge.parents[0] + "..." + merge.sha))
      : "Merged commits";
    const list = el("ol");
    for (const commit of commits.slice(0, 5)) {
      const title = commitTitle(repo, commit, () => {
        const detail = commitDetails(repo, commit);
        detail.querySelector(".detail-head").prepend(button("Back to merge", "text-link", () => {
          renderCommitRefs(article, repo);
          detail.replaceWith(article);
          title.focus();
        }));
      });
      list.append(el("li", "", title));
    }
    preview.replaceChildren(el("div", "detail-head", summary), list);
  } catch (error) {
    preview.textContent = error.message;
  }
}

function changeRow(repo, commit, marker, version, position) {
  const kind = marker === "Pinned" ? "pin" : commit.parents.length > 1 ? "merge" : "commit";
  const title = commitTitle(repo, commit, () => previewMerge(repo, commit, version, position));
  const row = el("li", "change " + kind, commit.pr && pullLink(repo, commit.pr), title,
    marker && badge(marker, "marker"), timeElement(commit.date));
  return clickableRow(row, title);
}

// Keep the pin or manifest edit below the expanded first-parent history.
function earlierChanges(repo, range, version, shown, count, render) {
  const label = () => "Show earlier changes (" + (count - shown) + ")";
  const error = el("span", "warning");
  error.setAttribute("role", "alert");
  const more = button(label(), "switch", async () => {
    if (more.ariaDisabled === "true") return;
    more.ariaDisabled = "true";
    more.textContent = "Loading…";
    error.textContent = "";
    try {
      const {commits, more: remaining} = await readHistory(repo, range, version, {changes_from: shown});
      if (!row.isConnected) return;
      const entries = commits.map((commit, i) => render(commit, {range, index: shown + i}));
      row.before(...entries);
      shown += entries.length;
      if (document.activeElement === more) entries[0]?.querySelector(".item-title").focus();
      if (!remaining) row.remove();
    } catch (failure) {
      error.textContent = " " + failure.message;
    } finally {
      more.ariaDisabled = "false";
      more.textContent = label();
    }
  });
  const row = el("li", "more", more, error);
  return row;
}

function changeList(repo, side, version) {
  const pinOnly = side === "pin-only";
  const changes = pinOnly ? repo.pin_only : repo.unpinned;
  const count = pinOnly ? repo.behind : repo.ahead;
  const title = pinOnly ? "Only in manifest" : count ? "Not in manifest" : "Recent changes";
  const context = el("span", "context", repo.name, repo.branch && el("span", "branch", " / " + repo.branch));
  const [base, tip] = pinOnly ? [repo.head, repo.pin] : [repo.pin, repo.head];
  const compare = count ? link(plural(count, "commit"), githubUrl(repo, "/compare/" + base + "..." + tip),
    "text-link") : null;
  if (compare) compare.title = "Compare changes on GitHub";
  const section = panel("changes", title, compare, context);
  const error = repo.errors.git || repo.errors.pin || repo.errors.activity;
  if (error) {
    section.append(el("p", "warning", error));
    return section;
  }
  if (repo.ahead && repo.behind) {
    const other = pinOnly ? "unpinned" : "pin-only";
    const toggle = button(pinOnly ? "Show branch changes" : "Show pin-only commits", "switch",
      () => section.replaceWith(changeList(repo, other, version)));
    section.append(el("div", "divergence", "Histories diverged. ", toggle));
  }
  const list = el("ol", "timeline");
  for (const commit of count ? changes.commits : repo.recent) {
    list.append(changeRow(repo, commit, commit.sha === repo.pin ? "Pinned" : null, version));
  }
  if (count && changes.count > changes.commits.length) {
    list.append(earlierChanges(repo, side, version, changes.commits.length, changes.count,
      (commit, position) => changeRow(repo, commit, null, version, position)));
  }
  if (count && !pinOnly && !repo.behind) list.append(changeRow(repo, repo.pinned, "Pinned", version));
  section.append(list);
  return section;
}

function projectActivity(root, version) {
  const count = root.since_manifest;
  const since = count == null ? null : el("span", "progress",
    (count ? plural(count, "change") : "No changes") + " since manifest update");
  const section = panel("activity", "Recent on " + root.branch, since);
  if (root.errors.activity) {
    section.append(el("p", "warning", root.errors.activity));
    return section;
  }
  const list = el("ol");
  function activityRow(commit, position) {
    const marker = commit.sha === root.manifest_change?.sha ? "Manifest updated" : null;
    const row = changeRow(root, commit, marker, version, position);
    row.lastElementChild.before(el("span", "author", commit.author));
    return row;
  }
  for (const commit of root.recent) list.append(activityRow(commit));
  if (count > root.recent.length) {
    list.append(earlierChanges(root, "since-manifest", version, root.recent.length, count, activityRow));
  }
  if (root.manifest_change && count >= root.recent.length) list.append(activityRow(root.manifest_change));
  section.append(list);
  return section;
}

function manifestHeading(root) {
  const source = link("manifest.yaml", githubUrl(root, "/blob/" + root.head + "/manifest.yaml"), "source");
  const heading = el("div", "page-head manifest-head", el("h1", "", "Manifest"), source);
  if (root.manifest_change) {
    heading.append(el("span", "muted", "Last changed ", timeElement(root.manifest_change.date)));
  }
  return heading;
}

export function showManifest(view, {repos, selected, version}) {
  const [root, ...deps] = repos;
  deps.sort((a, b) => status(a)[2] - status(b)[2]);
  const repo = selected && selected !== root ? selected : deps[0];
  const refocus = view.querySelector(".dependency:focus")?.hash === location.hash;
  view.replaceChildren(manifestHeading(root));
  const activity = projectActivity(root, version);
  if (repo) {
    const current = deps.filter((item) => item.status === "current").length;
    const choices = panel("dependencies", "Dependencies", el("span", "progress", current + "/" + deps.length + " current"));
    choices.append(...deps.map((item) => dependency(item, item === repo)));
    const side = repo.ahead ? "unpinned" : repo.behind ? "pin-only" : "branch";
    const components = el("div", "components", choices, changeList(repo, side, version));
    view.append(el("div", "overview", components, activity));
    if (refocus) choices.querySelector("[aria-current]").focus({preventScroll: true});
  } else {
    view.append(el("p", "empty", "The manifest lists no dependencies."), activity);
  }
}
