import {graphCells} from "./graph.js";
import {
  commitLink, dataTable, el, githubUrl, header, historyRoute, link,
  pinLabel, repositoryOptions, select, timeElement,
} from "./ui.js";

function rangeOptions(repo) {
  const options = [["head", "origin/" + repo.branch], ["all", "All origin branches"]];
  if (repo.pinSha) options.push(["delta", "Missing from pinned revision"], ["pin", "Pinned revision history"]);
  if (repo.behind) options.push(["pin-delta", "Missing from default branch"]);
  for (const branch of Object.keys(repo.branches || {}).sort()) {
    if (branch !== repo.branch) options.push(["branch:" + branch, "origin/" + branch]);
  }
  return options;
}

function revisionLinks(repo, scope) {
  const branch = scope.startsWith("branch:") ? scope.slice(7) : repo.branch;
  const tip = scope === "all" || scope === "pin" ? null : repo.branches?.[branch];
  const meta = el("span", "history-meta");
  if (tip) meta.append("origin/" + branch + " ", commitLink(repo, tip));
  if (repo.pinSha) {
    if (tip) meta.append(" · ");
    meta.append("Pin ", commitLink(repo, repo.pinSha, pinLabel(repo)));
    if (tip && tip !== repo.pinSha) {
      meta.append(" · ", link("Compare on GitHub", githubUrl(repo) + "/compare/" + repo.pinSha + "..." + tip));
    }
  }
  return meta.hasChildNodes() ? meta : null;
}

function commitLabels(repo, commits) {
  const labels = new Map(commits.map(({sha}) => [sha, []]));
  labels.get(repo.pinSha)?.push(el("span", "ref pinned mono", "manifest pin"));
  for (const [branch, sha] of Object.entries(repo.branches)) {
    labels.get(sha)?.push(el("span", "ref mono", "origin/" + branch));
  }
  for (const pr of repo.pulls || []) {
    const badges = labels.get(pr.headSha);
    if (!badges) continue;
    const badge = link("PR #" + pr.number, githubUrl(repo) + "/pull/" + pr.number, "ref pr-ref mono");
    badge.title = pr.title + " → " + pr.target;
    badges.push(badge);
  }
  return labels;
}

function graphTable(repo, commits) {
  const figures = graphCells(commits);
  const labels = commitLabels(repo, commits);
  const rows = commits.map((commit, i) => {
    const subject = el("td", "subject", commitLink(repo, commit.sha, commit.subject || "(no subject)"));
    const badges = labels.get(commit.sha);
    if (badges.length) subject.append(el("div", "ref-list", ...badges));
    return el("tr", "", el("td", "trace", figures[i]), subject,
      el("td", "", commitLink(repo, commit.sha)), el("td", "", timeElement(commit.date)));
  });
  const frame = dataTable("Commit history for " + repo.name, ["Graph", "Commit", "SHA", "Commit date"], "commit-table", rows);
  const width = Number(figures[0].getAttribute("width"));
  frame.style.setProperty("--trace-width", (width + 16) + "px");
  return frame;
}

function pagination(repo, scope, page, data) {
  const pager = el("div", "pager");
  if (page) pager.append(link("Newer", historyRoute(repo.name, scope, page - 1), "button"));
  if (data.commits.length) {
    const start = page * data.pageSize + 1;
    pager.append(el("span", "muted", `Commits ${start}–${start + data.commits.length - 1}`));
  }
  if (data.more) pager.append(link("Older", historyRoute(repo.name, scope, page + 1), "button"));
  return pager;
}

function renderPage(content, repo, scope, page, data) {
  if (data.commits.length) {
    content.replaceChildren(graphTable(repo, data.commits));
  } else {
    const empty = scope === "delta" && page === 0
      ? "The pinned revision includes every commit on this branch." : "No commits in this range.";
    content.replaceChildren(el("p", "empty", empty));
  }
  if (data.more || page) content.append(pagination(repo, scope, page, data));
}

export async function showHistory(view, {repos, repo, params, version}, refresh) {
  const options = rangeOptions(repo);
  const requested = params.get("scope") || "head";
  const available = options.some(([id]) => id === requested);
  const scope = available ? requested : "head";
  const page = Math.max(0, Number.parseInt(params.get("page") || "0", 10) || 0);
  const controls = el("div", "fields", select("Repository", repositoryOptions(repos), repo.name, (name) => {
    location.hash = historyRoute(name);
  }));
  if (repo.head) controls.append(select("Range", options, scope, (range) => {
    location.hash = historyRoute(repo.name, range);
  }));
  const content = el("div");
  view.replaceChildren(header("Commit graph", revisionLinks(repo, scope)), controls, content);
  if (!repo.head) {
    content.append(el("p", "warning", repo.gitError));
    return;
  }
  if (!available) {
    content.append(el("p", "warning", "This history range is no longer available. ",
      link("Open the default branch", historyRoute(repo.name))));
    return;
  }

  content.append(el("p", "empty", "Loading history…"));
  const query = new URLSearchParams({repo: repo.name, scope, page, version});
  try {
    const response = await fetch("/api/history?" + query);
    const data = await response.json();
    if (!content.isConnected) return;
    if (response.status === 409) {
      await refresh();
      return;
    }
    if (!response.ok) throw new Error(data.error);
    renderPage(content, repo, scope, page, data);
  } catch (error) {
    if (content.isConnected) content.replaceChildren(el("p", "warning", error.message));
  }
}
