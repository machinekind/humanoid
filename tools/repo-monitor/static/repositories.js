import {
  commitLink, dataTable, el, githubUrl, header, historyRoute, link, pinLabel, route,
} from "./ui.js";

function difference(repo, interactive = false) {
  if (repo.revision === null) return el("span", "status base", "Manifest");
  if (!repo.pinSha) return el("span", "unknown", "Unavailable");
  if (!repo.ahead && !repo.behind) return el("span", "status equal", "Matches pin");

  const count = (text, scope, title) => {
    if (!interactive) return text;
    const action = link(text, historyRoute(repo.name, scope));
    action.title = title;
    action.setAttribute("aria-label", title + " (" + text + ")");
    return action;
  };
  const badge = el("span", "status difference mono");
  if (repo.ahead) {
    badge.append(count("+" + repo.ahead, "delta", "Show commits on the default branch missing from the pinned revision"));
  }
  if (repo.ahead && repo.behind) badge.append(" / ");
  if (repo.behind) {
    badge.append(count("−" + repo.behind, "pin-delta", "Show commits in the pinned history missing from the default branch"));
  }
  return badge;
}

function graphLink(repo, text, classes) {
  const node = link(text, historyRoute(repo.name), classes);
  node.title = "Commit graph · " + repo.name;
  return node;
}

function pullCount(repo) {
  if (repo.pulls?.length === 0) return el("span", "pr-count mono", "0");
  const count = repo.pulls === null ? "Unavailable" : String(repo.pulls.length);
  const classes = repo.pulls === null ? "unknown" : "pr-count mono";
  const node = link(count, route("pr", {repo: repo.name}), classes);
  node.title = repo.prError || ("Pull requests · " + repo.name);
  return node;
}

function labeledCell(label, content) {
  const cell = el("td", "", content);
  cell.dataset.label = label;
  return cell;
}

function repositoryRow(repo) {
  const identity = el("th", "identity", graphLink(repo, repo.name, "repo-name"));
  identity.scope = "row";
  if (repo.slug) identity.append(el("small", "owner", repo.slug.split("/")[0]));

  const pin = repo.pinSha ? commitLink(repo, repo.pinSha, pinLabel(repo)) : el("span", "mono muted", repo.revision ?? "—");
  const headLength = /^[\da-f]{4,12}$/i.test(repo.revision) ? repo.revision.length : 8;
  const head = repo.head ? commitLink(repo, repo.head, repo.head.slice(0, headLength)) : "—";

  return el("tr", "", identity,
    labeledCell("Branch", el("span", "branch mono", repo.branch || "—")),
    labeledCell("Pin", pin),
    labeledCell("HEAD", head),
    el("td", "", repo.revision === null ? "—" : difference(repo, true)),
    labeledCell("PR", pullCount(repo)),
  );
}

function dependencyCard(repo) {
  const node = graphLink(repo, el("strong", "", repo.name), "map-node");
  const revision = repo.revision === null ? repo.head.slice(0, 8) : pinLabel(repo);
  node.append(el("span", "map-meta", el("span", "mono", revision), difference(repo)));
  return node;
}

function dependencyMap(repos) {
  const list = el("ul", "map-deps");
  for (const repo of repos.slice(1)) list.append(el("li", "", dependencyCard(repo)));
  const children = list.childElementCount ? list : el("p", "muted", "No dependencies.");
  const root = el("div", "map-root", dependencyCard(repos[0]));
  return el("div", "map-frame", el("div", "map", root, children));
}

export function showRepositories(view, repos, map) {
  const root = repos[0];
  const manifest = link("manifest.yaml @ " + root.head.slice(0, 8),
    githubUrl(root) + "/blob/" + root.head + "/manifest.yaml", "source-link mono");
  const controls = el("div", "switch", link("Table", "#repositories"), link("Dependency graph", "#map"));
  controls.children[map ? 1 : 0].setAttribute("aria-current", "true");
  const columns = ["Repository", "Origin branch", "Manifest pin", "Origin HEAD", "Difference", "Open PRs"];
  const content = map ? dependencyMap(repos) : dataTable("Repository revisions", columns, "repo-table", repos.map(repositoryRow));
  view.replaceChildren(header("Repositories", manifest, controls), content);
  for (const repo of repos) {
    const error = repo.gitError || repo.pinError;
    if (error) view.append(el("p", "warning", el("strong", "", repo.name), " · ", error));
  }
}
