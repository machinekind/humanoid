import {button, el, githubUrl, link, timeElement} from "./dom.js";

const dialog = document.getElementById("details");
dialog.addEventListener("click", (event) => {
  if (event.target === dialog) dialog.close();
});

export function closeDetails() {
  dialog.close();
}

export function showDetails(context, title, description, fields, url) {
  const close = button("Close", "close", () => dialog.close());
  close.setAttribute("aria-label", "Close details");
  const heading = el("h2", "", title);
  heading.id = "detail-title";
  const info = el("dl");
  for (const [label, value] of fields) {
    if (value != null && value !== "" && value !== false) info.append(el("dt", "", label), el("dd", "", value));
  }
  const article = el("article", "", el("div", "detail-head", el("span", "", context), close),
    heading, info, description && el("div", "description", description),
    link("Open on GitHub", url, "text-link"));
  dialog.replaceChildren(article);
  if (dialog.open) close.focus();
  else dialog.showModal();
  dialog.scrollTop = 0;
  return article;
}

export function pullLink(repo, number, classes = "number") {
  const node = link("#" + number, githubUrl(repo, "/pull/" + number), classes);
  node.title = "View pull request #" + number + " on GitHub";
  return node;
}

export function commitDetails(repo, commit) {
  const kind = commit.parents.length > 1 ? "Merge" : "Commit";
  return showDetails(repo.name + " / " + kind, commit.subject || "(no subject)", commit.body, [
    ["Author", commit.author], ["Committed", timeElement(commit.date, true)],
    ["Pull request", commit.pr && pullLink(repo, commit.pr, "text-link")],
    ["Revision", el("code", "", commit.sha)],
  ], githubUrl(repo, "/commit/" + commit.sha));
}

export function commitTitle(repo, commit, open = () => commitDetails(repo, commit)) {
  const title = button(commit.subject || "(no subject)", "item-title", open);
  title.title = title.textContent;
  return title;
}
