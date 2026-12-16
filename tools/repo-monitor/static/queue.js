import {showDetails} from "./details.js";
import {badge, button, clickableRow, el, githubUrl, link, plural, repositoryOptions, route,
  select, table, timeElement} from "./dom.js";

const reviews = {
  APPROVED: ["Approved", "good"],
  CHANGES_REQUESTED: ["Changes requested", "bad"],
  COMMENTED: ["Commented", "info"],
  REQUESTED: ["Requested", "waiting"],
  REVIEW_REQUIRED: ["Review required", "waiting"],
  NONE: ["No reviews", "muted"],
  UNKNOWN: ["Unavailable", "muted"],
};
const checks = {
  SUCCESS: ["Passed", "good"], FAILURE: ["Failed", "bad"], ERROR: ["Error", "bad"],
  PENDING: ["Running", "waiting"], EXPECTED: ["Waiting", "waiting"], UNKNOWN: ["Unavailable", "muted"],
};
const noChecks = ["No checks", "muted"];

function signal([text, tone], url) {
  return el("span", "signal " + tone, githubLink(text, url));
}

function githubLink(label, url) {
  return url?.startsWith("https://github.com/") ? link(label, url) : label;
}

function profile(login) {
  if (!login) return "Deleted user";
  return /^[\w-]+$/.test(login) ? link(login, "https://github.com/" + login) : login;
}

function commaList(values, render) {
  if (!values.length) return null;
  const list = el("span");
  for (const value of values) {
    if (list.hasChildNodes()) list.append(", ");
    list.append(render(value));
  }
  return list;
}

function reviewer(r) {
  if (r.team) return githubLink("Team " + r.name, r.url);
  return r.url ? githubLink(r.name, r.url) : profile(r.name);
}

function branches(repo, pr) {
  function branch(slug, name, label) {
    if (!slug || !name) return label;
    if (slug.toLowerCase() === repo.slug.toLowerCase() && !Object.hasOwn(repo.branches, name)) return label;
    const path = name.split("/").map(encodeURIComponent).join("/");
    return link(label, githubUrl({slug}, "/tree/" + path));
  }
  return el("code", "", branch(pr.source_repo, pr.source_branch, pr.source), " into ",
    branch(repo.slug, pr.target, pr.target));
}

function reviewFields(pr) {
  const requested = commaList(pr.requested, reviewer);
  if (requested && pr.reviews?.length === 0) return [[el("span", "waiting", "Review requested"), requested]];
  const submitted = commaList(pr.reviews || [], (r) =>
    el("span", "", profile(r.login), " · ", signal(reviews[r.state], r.url)));
  return [["Reviews", submitted || signal(reviews[pr.review])], ["Requested", requested]];
}

function matchesReview(pr, choice) {
  switch (choice) {
    case "": return true;
    case "reviewed": return Boolean(pr.reviews?.length);
    case "unreviewed": return pr.reviews?.length === 0;
    case "requested": return pr.requested.length > 0 || pr.review === "REVIEW_REQUIRED"
      || (!pr.draft && pr.reviews?.length === 0);
    default: return pr.review === choice;
  }
}

const pulls = {
  key: "pulls", name: "Pull request", noun: "pull request", path: "/pull/", related: "Closes",
  columns: [["review-cell", "Review"], ["check-cell", "Checks"]],
  links: (pr) => pr.closes,
  fields: (repo, pr) => [
    ["Branches", branches(repo, pr)],
    ...reviewFields(pr),
    [link("Checks", githubUrl(repo, "/pull/" + pr.number + "/checks")), signal(checks[pr.checks] || noChecks)],
    ["Merge", pr.conflict && signal(["Conflicts with the base branch", "bad"])],
  ],
  meta: (pr) => [pr.draft && badge("Draft"), pr.conflict && badge("Conflict", "tag bad")],
  cells(pr) {
    const review = signal(reviews[pr.review]);
    review.title = pr.requested.length ? "Requested from " + pr.requested.map((r) => r.name).join(", ") : "";
    return [el("td", "review-cell", review), el("td", "check-cell", signal(checks[pr.checks] || noChecks))];
  },
  filters: () => [
    ["state", "Pull request state", [["", "All states"], ["open", "Non-drafts"], ["draft", "Drafts"],
      ["conflict", "Conflicts"]]],
    ["review", "Review", [["", "All reviews"], ["unreviewed", "Unreviewed"], ["reviewed", "Reviewed"],
      ["requested", "Needs review"], ["APPROVED", "Approved"], ["CHANGES_REQUESTED", "Changes requested"],
      ["COMMENTED", "Commented"], ["UNKNOWN", "Unavailable"]]],
  ],
  matches: (pr, {state, review}) => (state !== "draft" || pr.draft) && (state !== "open" || !pr.draft)
    && (state !== "conflict" || pr.conflict) && matchesReview(pr, review),
  terms: (pr) => [pr.source, pr.target, ...pr.requested.map((r) => r.name), ...(pr.reviews || []).map((r) => r.login)],
};

const issues = {
  key: "issues", name: "Issue", noun: "issue", path: "/issues/", related: "Pull requests",
  columns: [["assigned-cell", "Assignees"]],
  links: (issue) => issue.pulls,
  fields: (repo, issue) => [
    ["Assigned to", commaList(issue.assignees, profile) || "Unassigned"],
    ["Labels", issue.labels.join(", ")],
    [link("Comments", githubUrl(repo, "/issues/" + issue.number)), issue.comments],
  ],
  meta(issue, repo, repos) {
    const labels = el("span", "labels", ...issue.labels.map((name) => badge(name)));
    labels.title = issue.labels.join(", ");
    return [
      ...issue.pulls.map((ref) => itemNumber(relatedRepo(repos, ref), pulls, ref.number, repo)),
      issue.labels.length > 0 && labels, issue.comments > 0 && el("span", "comments", plural(issue.comments, "comment")),
    ];
  },
  cells(issue) {
    const names = issue.assignees.join(", ");
    const cell = names ? el("td", "assigned-cell", el("span", "field-label", "Assigned to "),
      commaList(issue.assignees, profile))
      : el("td", "assigned-cell muted unassigned", "—");
    cell.title = names || "Unassigned";
    return [cell];
  },
  filters: (repos, params) => {
    const labels = new Set(repos.flatMap((repo) => (repo.issues || []).flatMap((issue) => issue.labels)));
    if (params.get("label")) labels.add(params.get("label"));
    return [
      ...labels.size ? [["label", "Label", [["", "All labels"], ...[...labels].sort().map((name) => [name, name])]]] : [],
      ["owner", "Assignment", [["", "Assignment"], ["assigned", "Assigned"], ["free", "Unassigned"]]],
    ];
  },
  matches: (issue, {label, owner}) => (!label || issue.labels.includes(label))
    && (owner !== "assigned" || issue.assignees.length > 0) && (owner !== "free" || !issue.assignees.length),
  terms: (issue) => [...issue.labels, ...issue.assignees],
};
pulls.other = issues;
issues.other = pulls;

function relatedRepo(repos, ref) {
  return repos.find((repo) => repo.slug?.toLowerCase() === ref.slug.toLowerCase());
}

function itemNumber(repo, kind, number, source) {
  let label = "#" + number;
  if (source) {
    if (source !== repo) label = repo.name + label;
    label = (kind === pulls ? "PR " : "Issue ") + label;
  }
  const node = link(label, githubUrl(repo, kind.path + number), source ? "text-link related-number" : "number");
  node.title = "View " + kind.noun + " #" + number + " in " + repo.name + " on GitHub";
  node.setAttribute("aria-label", source ? label + " on GitHub" : node.title);
  return node;
}

function preview(repos, kind, repo, item) {
  const fields = [["Opened by", profile(item.author)], ["Last update", timeElement(item.updated, true)],
    ...kind.fields(repo, item)];
  const refs = kind.links(item);
  if (refs.length) {
    const links = el("div", "related");
    for (const ref of refs) {
      const target = relatedRepo(repos, ref);
      const other = target[kind.other.key].find((entry) => entry.number === ref.number);
      const number = itemNumber(target, kind.other, ref.number, repo);
      const title = button(other.title, "item-title", () => preview(repos, kind.other, target, other));
      links.append(el("div", "", number, title));
    }
    fields.push([kind.related, links]);
  }
  showDetails(repo, kind.name + " #" + item.number, kind.path + item.number, item.title, item.body, fields);
}

function queueRow(repos, kind, repo, item, showRepo) {
  const title = button(item.title, "item-title", () => preview(repos, kind, repo, item));
  title.title = item.title;
  const author = el("div", "byline", profile(item.author));
  const number = itemNumber(repo, kind, item.number);
  const meta = el("div", "item-meta", ...kind.meta(item, repo, repos));
  const entry = el("div", "entry", number, el("div", "item-summary", title, author), meta);
  const row = el("tr", "", el("td", "title-cell", entry));
  if (showRepo) row.append(el("td", "project-cell", link(repo.name, githubUrl(repo))));
  row.append(...kind.cells(item), el("td", "date-cell", timeElement(item.updated)));
  return clickableRow(row, title);
}

function resultsTable(repos, kind, entries, grouped, showRepo) {
  const columns = [["title-cell", kind.name], ...showRepo ? [["project-cell", "Repository"]] : [],
    ...kind.columns, ["date-cell", "Updated"]];
  const node = table(kind.name + "s", columns, "queue");
  const groups = grouped ? Map.groupBy(entries, ({repo}) => repo) : new Map([[null, entries]]);
  for (const [repo, rows] of groups) {
    const body = node.createTBody();
    if (repo) {
      const heading = el("th", "group-title", link(repo.name, githubUrl(repo)), el("span", "total", rows.length));
      heading.scope = "rowgroup";
      heading.colSpan = columns.length;
      body.insertRow().append(heading);
    }
    body.append(...rows.map(({repo, item}) => queueRow(repos, kind, repo, item, showRepo)));
  }
  return node;
}

export function showQueue(view, {repos, params, pending, failure}, section) {
  const kind = section === "pr" ? pulls : issues;
  if (pending) {
    view.replaceChildren(el("p", "empty", failure ? "GitHub data unavailable." : "Reading GitHub activity…"));
    return;
  }
  // Results are grouped by repository unless the reader turns it off.
  const filters = {q: params.get("q") || "", group: params.get("group") === "none" ? "none" : ""};
  const search = el("input");
  search.type = "search";
  search.setAttribute("size-", "small");
  search.value = filters.q;
  search.placeholder = "Search " + kind.noun + "s";
  search.setAttribute("aria-label", search.placeholder);
  search.addEventListener("input", () => {
    filters.q = search.value;
    update();
  });
  const controls = el("div", "filters", el("label", "search", search));
  const fields = [["repo", "Repository", [["", "All repositories"], ...repositoryOptions(repos)]],
    ...kind.filters(repos, params)];
  for (const [key, label, options] of fields) {
    filters[key] = options.some(([id]) => id === params.get(key)) ? params.get(key) : "";
    const control = select(label, options, filters[key], (value) => {
      filters[key] = value;
      update();
    });
    control.dataset.filter = key;
    controls.append(control);
  }
  const group = el("input");
  group.type = "checkbox";
  group.setAttribute("aria-label", "Group by repository");
  group.setAttribute("is-", "checkbox");
  group.addEventListener("change", () => {
    filters.group = group.checked ? "" : "none";
    update();
  });
  const reset = link("Clear filters", "#" + section, "text-link reset");
  const total = el("span", "total");
  total.setAttribute("aria-live", "polite");
  const heading = el("div", "panel-head", el("h1", "", "Open " + kind.noun + "s", total), reset,
    el("label", "group", group, "Group by repo"));
  const panel = el("div", "filter-panel", heading, controls);
  panel.setAttribute("box-", "square");
  const results = el("div", "results");
  view.replaceChildren(panel, results);

  function update() {
    const url = route(section, filters);
    history.replaceState(null, "", url);
    document.querySelector("nav [aria-current]").href = url;
    const visible = repos.filter((repo) => !filters.repo || filters.repo === repo.name);
    const grouped = filters.group !== "none" && !filters.repo;
    group.checked = grouped;
    group.disabled = Boolean(filters.repo);
    reset.hidden = !Object.entries(filters).some(([key, value]) => key !== "group" && value);
    total.hidden = reset.hidden;
    results.replaceChildren();
    const unavailable = visible.filter((repo) => repo[kind.key] === null);
    for (const [message, affected] of Map.groupBy(unavailable, (repo) => repo.errors[kind.key])) {
      results.append(el("p", "warning", affected.map((repo) => repo.name).join(", "), " · ", message));
    }
    const query = filters.q.trim().replace(/^@/, "").toLowerCase();
    const entries = visible.flatMap((repo) => (repo[kind.key] || []).map((item) => ({repo, item})))
      .filter(({repo, item}) => kind.matches(item, filters) && [repo.name, item.title, "#" + item.number,
        item.author, ...kind.terms(item)].join(" ").toLowerCase().includes(query))
      .sort((a, b) => b.item.updated.localeCompare(a.item.updated) || b.item.number - a.item.number);
    total.textContent = unavailable.length ? entries.length ? entries.length + "+" : "?" : entries.length;
    if (entries.length) {
      results.append(resultsTable(repos, kind, entries, grouped, !grouped && !filters.repo));
    } else if (unavailable.length < visible.length) {
      results.append(el("p", "empty", reset.hidden ? "No open " + kind.noun + "s in available repositories."
        : "No results match these filters."));
    }
  }
  update();
}
