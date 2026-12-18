import {button, commaList, el, githubRefUrl, githubUrl, link, timeElement} from "./dom.js";

let repositories;
const dialog = document.getElementById("details");
dialog.addEventListener("click", (event) => {
  if (event.target === dialog) dialog.close();
});

export function closeDetails() {
  dialog.close();
}

export function showDetails(repo, label, path, title, description, fields) {
  const project = link(repo.name, githubUrl(repo));
  project.title = "View " + repo.slug + " on GitHub";
  const reference = link(label, githubUrl(repo, path));
  reference.title = "View " + label + " on GitHub";
  reference.setAttribute("aria-label", label + " in " + repo.name + " on GitHub");
  reference.autofocus = true;
  const context = el("span", "detail-path", el("span", "", project, "/"), reference);
  const close = button("Close", "close", () => dialog.close());
  close.setAttribute("aria-label", "Close details");
  const header = el("div", "detail-head", context, close);
  const heading = el("h2", "", title);
  heading.id = "detail-title";
  const info = el("dl");
  for (const [label, value] of fields) {
    if (value != null && value !== "" && value !== false) info.append(el("dt", "", label), el("dd", "", value));
  }
  const article = el("article", "", header, heading, info, description && el("div", "description", description));
  dialog.replaceChildren(article);
  if (dialog.open) reference.focus();
  else dialog.showModal();
  dialog.scrollTop = 0;
  return article;
}

export function pullLink(repo, number, classes = "number") {
  const node = link("#" + number, githubUrl(repo, "/pull/" + number), classes);
  node.title = "View pull request #" + number + " in " + repo.name + " on GitHub";
  node.setAttribute("aria-label", node.title);
  return node;
}

// History rows and merge previews can outlive the snapshot that created them.
export function updateCommitRefs(repos) {
  repositories = repos;
  if (dialog.open) renderCommitRefs(dialog.firstElementChild);
}

export function renderCommitRefs(article, initial) {
  const {name, slug, sha} = article.dataset;
  if (!sha) return;
  const repo = repositories ? repositories.find((item) => item.name === name && item.slug === slug) : initial;
  const info = article.querySelector("dl");
  function names(targets = {}) {
    return Object.keys(targets).filter((name) => targets[name] === sha).sort();
  }
  const branches = names(repo?.branches);
  const tags = names(repo?.tags);
  const key = JSON.stringify([branches, tags]);
  if (info.dataset.refs === key) return;
  info.dataset.refs = key;
  for (const field of info.querySelectorAll(".commit-ref")) field.remove();
  for (const [label, refs, path] of [["Branches", branches, "/tree/"], ["Tags", tags, "/releases/tag/"]]) {
    const links = commaList(refs, (name) => link(name, githubRefUrl(repo, path, name)));
    if (links) info.append(el("dt", "commit-ref", label), el("dd", "commit-ref", el("code", "", links)));
  }
}

export function commitDetails(repo, commit) {
  const kind = commit.parents.length > 1 ? "Merge" : "Commit";
  const label = kind + " " + commit.sha.slice(0, 8);
  const article = showDetails(repo, label, "/commit/" + commit.sha, commit.subject || "(no subject)", commit.body, [
    ["Author", commit.author], ["Committed", timeElement(commit.date, true)],
    ["Pull request", commit.pr && pullLink(repo, commit.pr, "text-link related-number")],
    ["Revision", el("code", "", commit.sha)],
  ]);
  Object.assign(article.dataset, {name: repo.name, slug: repo.slug, sha: commit.sha});
  renderCommitRefs(article, repo);
  return article;
}

export function commitTitle(repo, commit, open = () => commitDetails(repo, commit)) {
  const title = button(commit.subject || "(no subject)", "item-title", open);
  title.title = title.textContent;
  return title;
}
