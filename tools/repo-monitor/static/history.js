import {readHistory} from "./api.js";
import {commitTitle, pullLink} from "./details.js";
import {badge, button, clickableRow, el, githubUrl, historyRoute, link, plural, repositoryOptions, route,
  select, separator, table, timeElement} from "./dom.js";
import {graphCells} from "./graph.js";

function labels(repo) {
  const refs = new Map();
  const add = (sha, node) => refs.set(sha, [...refs.get(sha) || [], node]);
  if (repo.pin) add(repo.pin, badge("Pinned", "marker"));
  if (repo.manifest_change) add(repo.manifest_change.sha, badge("Manifest updated", "marker"));
  for (const [branch, sha] of Object.entries(repo.branches)) add(sha, badge(branch, "tag branch"));
  for (const pr of repo.pulls || []) {
    const node = pullLink(repo, pr.number);
    node.title = pr.title;
    add(pr.head_sha, node);
  }
  return refs;
}

function commitRow(repo, commit, refs, graph, merged) {
  const title = commitTitle(repo, commit);
  const subject = el("div", "subject", title, commit.pr && pullLink(repo, commit.pr));
  const badges = refs.get(commit.sha);
  if (badges) {
    const list = el("span", "refs", ...badges);
    list.title = badges.map((node) => node.textContent).join(", ");
    subject.append(list);
  }
  const row = el("tr", "", el("td", "trace", graph), el("td", "title-cell", subject),
    el("td", "author-cell", commit.author), el("td", "date-cell", timeElement(commit.date)));
  row.dataset.commit = commit.sha;
  row.classList.toggle("unmerged", !merged);
  return clickableRow(row, title);
}

function field(label, options, value, change) {
  return el("label", "", el("span", "", label), select(label, options, value, change));
}

class HistoryView {
  constructor(view, {repos, selected, params, version, sync}) {
    Object.assign(this, {repos, repo: selected || repos[0], range: params.get("range") || "all", version, sync});
    this.controls = el("div", "filters");
    this.heading = el("div", "page-head history-head", el("h1", "", "Commit graph"), this.controls);
    this.grid = table("Commits in " + this.repo.name, [["trace", "Graph"], ["title-cell", "Commit"],
      ["author-cell", "Author"], ["date-cell", "Date"]], "commit-table");
    this.body = this.grid.createTBody();
    this.frame = el("div", "graph-panel", this.grid);
    this.end = el("div", "end");
    this.end.setAttribute("role", "status");
    this.observer = new IntersectionObserver(([entry]) => {
      if (entry.isIntersecting) this.load();
    }, {rootMargin: "500px"});
    this.page = 0;
    view.replaceChildren(this.heading, this.frame, this.end);
    this.reset();
  }

  // Only a change to the drawn ranges or labels reloads the graph.
  key(repo, repos) {
    const pulls = (repo.pulls || []).map(({head_sha, number, title}) => [head_sha, number, title]);
    const ranges = repo.ranges.filter((item) => item.listed || item.id === this.range);
    return JSON.stringify([ranges, pulls, repositoryOptions(repos)]);
  }

  update({repos, selected, version}) {
    const repo = selected || repos[0];
    const changed = this.key(this.repo, this.repos) !== this.key(repo, repos);
    Object.assign(this, {repos, repo, version});
    if (changed) this.reset();
  }

  destroy() {
    this.observer.disconnect();
    this.request?.abort();
    this.request = null;
    this.more = false;
  }

  reset() {
    this.destroy();
    const repo = this.repo;
    this.selected = repo.ranges.find((item) => item.id === this.range);
    const options = repo.ranges.filter((item) => item.listed || item === this.selected).map(({id, label}) => [id, label]);
    this.controls.replaceChildren(field("Repository", repositoryOptions(this.repos), repo.name, (name) => {
      location.hash = route("history", {repo: name});
    }));
    if (repo.head) {
      this.controls.append(field("Branch or range", options, this.range, (id) => {
        location.hash = historyRoute(repo, id);
      }));
    }
    this.controls.append(separator());
    if (!this.selected) {
      this.frame.hidden = true;
      this.end.replaceChildren(repo.errors.git || "This range is unavailable.",
        link("Default branch", historyRoute(repo, "branch"), "text-link"));
      return;
    }
    const [base, tip] = this.selected.compare || [];
    if (base !== tip) {
      const compare = link(el("span", "", "Compare files"), githubUrl(repo, "/compare/" + base + "..." + tip),
        "text-link compare");
      compare.setAttribute("aria-label", "Compare files on GitHub");
      this.controls.append(compare);
    }
    // Keep the reader's place and the loaded pages when the snapshot changes.
    const anchor = this.anchor();
    const pages = Math.max(1, this.page);
    Object.assign(this, {refs: labels(repo), commits: [], mainParents: [], unmerged: new Set(),
      page: 0, more: true});
    this.body.replaceChildren();
    this.load(pages, anchor);
  }

  anchor() {
    if (!window.scrollY) return null;
    const top = this.heading.getBoundingClientRect().bottom + this.grid.tHead.offsetHeight;
    const row = [...this.body.rows].find((item) => item.getBoundingClientRect().bottom > top);
    return row && {sha: row.dataset.commit, top: row.getBoundingClientRect().top};
  }

  async load(pages = 1, anchor = null) {
    if (!this.more || this.request || !this.end.isConnected) return;
    this.observer.disconnect();
    const request = this.request = new AbortController();
    this.end.textContent = "Loading commits…";
    try {
      while (pages > 0 && this.more) {
        const version = this.version;
        try {
          const data = await readHistory(this.repo, this.range, version, {page: this.page, signal: request.signal});
          if (request.signal.aborted) return;
          this.append(data);
          pages--;
        } catch (error) {
          if (error.status !== 409) throw error;
          // The update from a newer snapshot resets the view or sets its version.
          await this.sync();
          if (request.signal.aborted) return;
          if (this.version === version) throw error;
        }
      }
      const row = anchor && this.body.querySelector('[data-commit="' + anchor.sha + '"]');
      if (row) window.scrollBy(0, row.getBoundingClientRect().top - anchor.top);
      this.finish();
    } catch (error) {
      if (!request.signal.aborted) {
        this.end.replaceChildren(el("span", "bad", error.message), button("Retry", "text-link", () => this.load()));
      }
    } finally {
      if (this.request === request) this.request = null;
    }
  }

  append({commits, more, unmerged, main = this.repo.head, main_parents = [], next}) {
    this.more = more;
    if (!this.page) this.mainTip = main;
    this.page++;
    unmerged.forEach((sha) => this.unmerged.add(sha));
    // Lanes stay open across pages. A finished comparison is drawn again,
    // so that edges to parents outside it end on their own rows.
    const comparison = Boolean(this.selected.compare);
    if (comparison) {
      this.commits.push(...commits);
      this.mainParents.push(...main_parents);
    }
    const finished = comparison && !more;
    if (this.page === 1 || finished) this.graph = {main: this.mainTip};
    this.graph.mainParents = finished ? this.mainParents : main_parents;
    const cells = graphCells(finished ? this.commits : commits, this.graph, finished, this.unmerged, next);
    const offset = finished ? this.body.rows.length : 0;
    if (finished) [...this.body.rows].forEach((row, i) => row.cells[0].replaceChildren(cells[i]));
    this.body.append(...commits.map((commit, i) =>
      commitRow(this.repo, commit, this.refs, cells[offset + i], !this.unmerged.has(commit.sha))));
    this.grid.style.setProperty("--lanes", this.graph.columns || 1);
    this.grid.classList.toggle("dense", this.graph.columns > 7);
    this.frame.hidden = !this.body.rows.length;
  }

  finish() {
    const count = this.body.rows.length;
    if (this.more) {
      this.end.textContent = "";
      this.observer.observe(this.end);
    } else if (!count) {
      this.end.textContent = "No commits in this range.";
    } else {
      this.end.textContent = this.selected.compare ? plural(count, "commit") + " in this comparison" : "End of history";
    }
  }
}

export function showHistory(view, context) {
  return new HistoryView(view, context);
}
