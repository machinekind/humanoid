const shortDate = new Intl.DateTimeFormat("en-GB", {day: "numeric", month: "short"});
const longDate = new Intl.DateTimeFormat("en-GB", {day: "numeric", month: "short", year: "numeric"});
const fullDate = new Intl.DateTimeFormat("en-GB", {dateStyle: "long", timeStyle: "short"});

export function el(tag, classes = "", ...parts) {
  const node = document.createElement(tag);
  if (classes) node.className = classes;
  node.append(...parts.filter((part) => part != null && part !== false));
  return node;
}

export function plural(count, noun) {
  return count + " " + noun + (count === 1 ? "" : "s");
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

export function button(text, classes, action) {
  const node = el("button", classes, text);
  node.type = "button";
  node.setAttribute("size-", "small");
  node.addEventListener("click", action);
  return node;
}

export function badge(text, classes = "tag") {
  const node = el("span", classes, text);
  node.setAttribute("is-", "badge");
  node.setAttribute("variant-", "background1");
  return node;
}

export function separator() {
  const line = el("span");
  line.setAttribute("is-", "separator");
  line.setAttribute("aria-hidden", "true");
  return line;
}

// A click anywhere on a row opens it, unless the reader selects text or uses another control.
export function clickableRow(row, trigger) {
  row.addEventListener("click", (event) => {
    if (!event.target.closest("a, button") && !window.getSelection().toString()) trigger.click();
  });
  return row;
}

export function timeElement(value, exact = false) {
  const moment = new Date(value);
  const recent = moment.getFullYear() === new Date().getFullYear();
  const node = el("time", "", (exact ? fullDate : recent ? shortDate : longDate).format(moment));
  node.dateTime = value;
  node.title = fullDate.format(moment);
  return node;
}

export function route(view, options = {}) {
  const query = new URLSearchParams(Object.entries(options).filter(([, value]) => value));
  return "#" + view + (query.size ? "?" + query : "");
}

export function githubUrl(repo, path = "") {
  return "https://github.com/" + repo.slug + path;
}
