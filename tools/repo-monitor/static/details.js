import {button, el, githubUrl, link, timeElement} from "./dom.js";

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

export function commitDetails(repo, commit) {
  const kind = commit.parents.length > 1 ? "Merge" : "Commit";
  const label = kind + " " + commit.sha.slice(0, 8);
  return showDetails(repo, label, "/commit/" + commit.sha, commit.subject || "(no subject)", commit.body, [
    ["Author", commit.author], ["Committed", timeElement(commit.date, true)],
    ["Pull request", commit.pr && pullLink(repo, commit.pr, "text-link related-number")],
    ["Revision", el("code", "", commit.sha)],
  ]);
}

export function commitTitle(repo, commit, open = () => commitDetails(repo, commit)) {
  const title = button(commit.subject || "(no subject)", "item-title", open);
  title.title = title.textContent;
  return title;
}
