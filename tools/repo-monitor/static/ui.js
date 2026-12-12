const shortDate = new Intl.DateTimeFormat("en-GB", {dateStyle: "short", timeStyle: "short"});
const fullDate = new Intl.DateTimeFormat("en-GB", {dateStyle: "full", timeStyle: "long"});

export function el(tag, classes = "", ...parts) {
  const node = document.createElement(tag);
  if (classes) node.className = classes;
  node.append(...parts);
  return node;
}

export function link(text, href, classes = "") {
  const anchor = el("a", classes, text);
  anchor.href = href;
  if (href.startsWith("https://")) {
    anchor.target = "_blank";
    anchor.rel = "noopener noreferrer";
  }
  return anchor;
}

export function route(view, options = {}) {
  const query = new URLSearchParams(Object.entries(options).filter(([, value]) => value));
  return "#" + view + (query.size ? "?" + query : "");
}

export function historyRoute(name, scope, page) {
  return route("history", {repo: name, scope, page});
}

export function timeElement(value) {
  const moment = new Date(value);
  const node = el("time", "", shortDate.format(moment));
  node.dateTime = value;
  node.title = fullDate.format(moment);
  return node;
}

export function githubUrl(repo) {
  return "https://github.com/" + repo.slug;
}

export function commitLink(repo, sha, label = sha.slice(0, 8)) {
  const node = link(label, githubUrl(repo) + "/commit/" + encodeURIComponent(sha), "sha mono");
  node.title = sha;
  return node;
}

export function pinLabel(repo) {
  return /^[\da-f]{13,40}$/i.test(repo.revision) ? repo.revision.slice(0, 8) : repo.revision;
}

export function header(title, subtitle, controls) {
  const group = el("div", "", el("h1", "", title));
  if (subtitle) group.append(el("div", "subtitle", subtitle));
  const node = el("div", "section-head", group);
  if (controls) node.append(controls);
  return node;
}

export function repositoryOptions(repos) {
  return repos.map(({name}) => [name, name]);
}

export function select(label, options, value, change) {
  const field = el("select");
  for (const [id, text] of options) {
    const option = el("option", "", text);
    option.value = id;
    field.append(option);
  }
  field.value = value;
  field.addEventListener("change", () => change(field.value));
  return el("label", "field", el("span", "", label), field);
}

export function dataTable(label, columns, classes, rows) {
  const table = el("table", classes);
  table.setAttribute("aria-label", label);
  const head = table.createTHead().insertRow();
  for (const column of columns) {
    const cell = el("th", "", column);
    cell.scope = "col";
    head.append(cell);
  }
  const body = table.createTBody();
  for (const row of rows) body.append(row);

  const frame = el("div", "table-frame", table);
  frame.tabIndex = 0;
  frame.setAttribute("role", "region");
  frame.setAttribute("aria-label", label);
  return frame;
}
