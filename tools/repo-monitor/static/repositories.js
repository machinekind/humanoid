import {
  commitLink, dataTable, el, githubUrl, header, historyRoute, link, pinLabel,
} from "./ui.js";

function difference(repo) {
  if (!repo.pinSha) return el("span", "unknown", "Unavailable");
  if (!repo.ahead && !repo.behind) return el("span", "status equal", "Matches pin");

  const count = (text, scope, title) => {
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
    el("td", "", repo.revision === null ? "—" : difference(repo)),
  );
}

export function showRepositories(view, repos) {
  const root = repos[0];
  const manifest = link("manifest.yaml @ " + root.head.slice(0, 8),
    githubUrl(root) + "/blob/" + root.head + "/manifest.yaml", "source-link mono");
  const columns = ["Repository", "Origin branch", "Manifest pin", "Origin HEAD", "Difference"];
  const content = dataTable("Repository revisions", columns, "repo-table", repos.map(repositoryRow));
  view.replaceChildren(header("Repositories", manifest), content);
  for (const repo of repos) {
    const error = repo.gitError || repo.pinError;
    if (error) view.append(el("p", "warning", el("strong", "", repo.name), " · ", error));
  }
}
