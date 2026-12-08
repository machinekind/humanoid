import {
  dataTable, el, githubUrl, header, historyRoute, link, repositoryOptions, route, select, timeElement,
} from "./ui.js";

export function pullTotal(repos) {
  const known = repos.filter((repo) => repo.pulls !== null);
  const count = known.reduce((total, repo) => total + repo.pulls.length, 0);
  if (known.length === repos.length) return String(count);
  return count ? "≥" + count : "—";
}

function pullBranches(repo, pr) {
  let source = el("span", "mono", pr.source);
  if (pr.originBranch && repo.branches?.[pr.originBranch] === pr.headSha) {
    const scope = pr.originBranch === repo.branch ? "head" : "branch:" + pr.originBranch;
    source = link(pr.source, historyRoute(repo.name, scope), "mono");
  }
  return el("div", "pr-branches", source, el("span", "", "→"), el("span", "mono", pr.target));
}

function pullRow(repo, pr, showRepo) {
  const title = link(pr.title, githubUrl(repo) + "/pull/" + pr.number, "pr-title");
  const meta = el("div", "pr-meta", el("span", "mono", "#" + pr.number));
  if (pr.author) meta.append(" · @" + pr.author);
  if (pr.draft) meta.append(el("span", "ref", "Draft"));

  const row = el("tr", "", el("td", "", title, meta));
  if (showRepo) row.append(el("td", "", link(repo.name, historyRoute(repo.name), "repo-ref")));
  row.append(el("td", "", pullBranches(repo, pr)), el("td", "", timeElement(pr.updated)));
  return row;
}

export function showPulls(view, repos, selected) {
  const filter = select("Repository", [["", "All repositories"], ...repositoryOptions(repos)],
    selected?.name || "", (name) => { location.hash = route("pr", {repo: name}); });
  view.replaceChildren(header("Open pull requests", null, filter));

  const visible = selected ? [selected] : repos;
  const missing = visible.filter((repo) => repo.prError);
  for (const repo of missing) {
    const warning = el("p", "warning", el("strong", "", repo.name), " · ", repo.prError);
    if (repo.slug) warning.append(" ", link("View pull requests on GitHub", githubUrl(repo) + "/pulls"));
    view.append(warning);
  }

  const items = visible.flatMap((repo) => (repo.pulls || []).map((pr) => ({repo, pr})));
  if (!items.length) {
    if (missing.length === visible.length) return;
    const message = missing.length ? "No open pull requests in the repositories that returned data." : "No open pull requests.";
    view.append(el("p", "empty", message));
    return;
  }
  items.sort((a, b) => b.pr.updated.localeCompare(a.pr.updated)
    || a.repo.name.localeCompare(b.repo.name) || b.pr.number - a.pr.number);
  const columns = selected ? ["Pull request"] : ["Pull request", "Repository"];
  const rows = items.map(({repo, pr}) => pullRow(repo, pr, !selected));
  view.append(dataTable("Open pull requests", [...columns, "Branches", "Last updated"], "pull-table", rows));
}
