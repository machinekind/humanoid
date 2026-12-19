import assert from "node:assert/strict";
import test from "node:test";

import {graphCells, graphRows} from "./static/graph.js";

const commit = (sha, ...parents) => ({sha, parents});

test("open branches reserve the second column for merged work, even before the main tip", () => {
  const state = {main: "merge"};
  const rows = graphRows([
    commit("ahead", "merge"), commit("open", "base"), commit("merge", "base", "feature"),
    commit("feature", "base"), commit("base"),
  ], state, false, new Set(["ahead", "open"]));
  assert.deepEqual(rows.map((row) => row.column), [2, 2, 0, 1, 0]);
  assert.deepEqual(rows[2].ends.map(({target}) => target), [0, 1]);
  assert.deepEqual(rows[4].converging, [2]);
  assert.equal(state.columns, 3);
  assert.deepEqual(state.lanes, []);
});

test("parallel unmerged work stays to the right, including roots and cut edges", () => {
  const state = {main: "base"};
  const rows = graphRows([
    commit("a", "shared", "b"), commit("b", "shared"), commit("c"), commit("shared", "base"),
  ], state, true, new Set(["a", "b", "c", "shared"]));
  assert.deepEqual(rows.map((row) => row.column), [2, 3, 3, 2]);
  assert.deepEqual(rows[3].ends, [{target: 2, outside: true}]);
  assert.equal(state.columns, 4);
  assert.deepEqual(state.lanes, []);
});

test("a merged feature keeps its column when an open branch reaches it first", () => {
  const state = {main: "merge"};
  const open = new Set(["follow-up"]);
  const first = graphRows([commit("follow-up", "feature"), commit("merge", "base", "feature")],
    state, false, open, "feature");
  assert.deepEqual(first.map((row) => row.column), [2, 0]);
  assert.deepEqual(first[1].ends.map(({target}) => target), [0, 1]);
  const [feature, base] = graphRows([commit("feature", "base"), commit("base")], state, false, open);
  assert.equal(feature.column, 1);
  assert.deepEqual(feature.converging, [2]);
  assert.deepEqual(base.incoming, [0]);
});

test("a page of open work fits beside a merge waiting for its feature", () => {
  const state = {main: "merge"};
  const open = new Set(["ahead", "fork"]);
  const [merge] = graphRows([commit("merge", "base", "feature")], state, false, open, "feature");
  assert.deepEqual(merge.ends.map(({target}) => target), [0, 1]);
  const middle = graphRows([commit("ahead", "fork"), commit("fork", "feature")], state, false, open, "feature");
  assert.deepEqual(middle.map((row) => row.column), [2, 2]);
  const [feature] = graphRows([commit("feature", "base"), commit("base")], state, false, open);
  assert.deepEqual(feature.incoming, [0, 1]);
  assert.equal(feature.column, 1);
  assert.equal(state.columns, 3);
});

test("successive merges on a trunk keep its first parents below it at every depth", () => {
  const commits = [
    commit("main", "base", "trunk"), commit("trunk", "previous", "feature"),
    commit("feature", "start", "inner"), commit("inner", "start"), commit("start", "previous"),
    commit("previous", "origin", "topic"), commit("topic", "origin"), commit("origin", "base"),
    commit("base"),
  ];
  const state = {main: "main"};
  const rows = graphRows(commits, state);
  assert.deepEqual(rows.map((row) => row.column), [0, 1, 2, 3, 2, 1, 2, 1, 0]);
  for (const index of [0, 1, 2, 5]) {
    const {column, ends} = rows[index];
    assert.deepEqual(ends.map(({target}) => target), [column, column + 1]);
  }
  assert.equal(state.preferred.size, 0);
  const paged = {main: "main"};
  const split = commits.flatMap((commit, i) => graphRows([commit], paged, false, new Set(), commits[i + 1]?.sha));
  assert.deepEqual(split, rows);
});

test("merging the default branch into a trunk leaves both first-parent lines in place", () => {
  const rows = graphRows([
    commit("main", "release", "trunk"), commit("trunk", "start", "release"),
    commit("release", "base", "topic"), commit("topic", "base"), commit("start", "base"), commit("base"),
  ], {main: "main"});
  assert.deepEqual(rows.map((row) => row.column), [0, 1, 0, 2, 1, 0]);
  assert.deepEqual(rows[1].ends.map(({target}) => target), [1, 0.5]);
  assert.deepEqual(rows[4].incoming, [0, 1]);
});

test("a nested branch skips a busy column and a parallel branch reuses the second column", () => {
  const commits = [
    commit("merge", "previous", "nested"), commit("previous", "base", "sibling"),
    commit("nested", "first", "inner"), commit("inner", "first"), commit("first", "base"),
    commit("sibling", "base"), commit("base"),
  ];
  const state = {main: "merge"};
  const open = new Set();
  const rows = graphRows(commits, state, false, open);
  assert.deepEqual(rows.map((row) => row.column), [0, 0, 1, 3, 1, 1, 0]);
  assert.deepEqual(rows[2].ends.map(({target}) => target), [1, 3]);
  assert.deepEqual(rows[3].ends.map(({target}) => target), [1]);
  assert.deepEqual(rows[5].converging, [2]);
  assert.deepEqual(state.lanes, []);
  const paged = {main: "merge"};
  const split = [...graphRows(commits.slice(0, 3), paged, false, open, "inner"),
    ...graphRows(commits.slice(3), paged, false, open)];
  assert.deepEqual(split, rows);
});

test("overlapping merges give the second column to the first visible side branch", () => {
  const state = {main: "newer"};
  const first = graphRows([commit("newer", "older", "late"), commit("older", "base", "early")],
    state, false, new Set(), "early");
  assert.deepEqual(first.map((row) => row.ends[1].target), [2, 1]);
  const rest = graphRows([commit("early", "base"), commit("late", "base"), commit("base")], state);
  assert.deepEqual(rest.map((row) => row.column), [1, 1, 0]);
  assert.deepEqual(rest[1].converging, [2]);
});

test("a merge on the last row of a page keeps both parents in their columns", () => {
  const page = Array.from({length: 39}, (_, i) => commit("c" + i, "c" + (i + 1)));
  page.push(commit("c39", "main", "side"));
  const next = [commit("side", "main"), commit("main")];
  const state = {};
  const first = graphRows(page, state);
  assert.deepEqual(state.lanes, ["main", "side"]);
  const second = graphRows(next, state);
  assert.deepEqual(second[0], {
    column: 1, incoming: [0, 1], converging: [], ends: [{target: 0, outside: false}],
  });
  assert.deepEqual([...first, ...second], graphRows([...page, ...next], {}));
  assert.deepEqual(state.lanes, []);
});

test("a new tip reuses a free column without moving a pending parent", () => {
  const state = {};
  const rows = graphRows([
    commit("merge", "root", "side"), commit("root"),
    commit("tip", "base"), commit("side", "base"), commit("base"),
  ], state);
  assert.deepEqual(rows.map((row) => row.column), [0, 0, 0, 1, 0]);
  assert.deepEqual(rows[2].incoming, [1]);
  assert.deepEqual(rows[4].incoming, [0]);
  assert.equal(state.columns, 2);
});

test("a comparison ends outside edges without continuing them into other rows", () => {
  const state = {};
  const rows = graphRows([commit("merge", "base", "side"), commit("side", "base")], state, true);
  assert.deepEqual(rows[0].ends, [{target: 2, outside: true}, {target: 1, outside: false}]);
  assert.deepEqual(rows[1].incoming, [1]);
  assert.deepEqual(rows[1].ends, [{target: 1, outside: true}]);
  assert.equal(state.columns, 3);
  assert.deepEqual(state.lanes, []);
});

test("the main line keeps the first column when a branch reaches its history first", () => {
  // A stale branch forked from base before the main line reached it.
  const state = {main: "head"};
  const rows = graphRows([
    commit("stale", "base"), commit("head", "middle"), commit("middle", "base"), commit("base"),
  ], state, false, new Set(["stale"]));
  assert.deepEqual(rows.map((row) => row.column), [2, 0, 0, 0]);
  assert.deepEqual(rows[0].incoming, []);
  assert.deepEqual(rows[1].incoming, [2]);
  assert.deepEqual(rows[3].converging, [2]);
  assert.equal(state.main, null);
  assert.deepEqual(state.lanes, []);
});

test("a branch based on a merge at the main tip turns into the first column before the merge", () => {
  const state = {main: "merge"};
  const [tip] = graphRows([commit("new", "merge")], state, false, new Set(["new"]));
  assert.equal(tip.column, 2);
  assert.deepEqual(tip.ends, [{target: 0, outside: false}]);
  assert.deepEqual(state.lanes, ["merge"]);

  const [merge] = graphRows([commit("merge", "base", "side")], state);
  assert.deepEqual(merge.incoming, [0]);
  assert.deepEqual(merge.converging, []);
  assert.deepEqual(merge.ends.map(({target}) => target), [0, 1]);
  assert.deepEqual(state.lanes, ["base", "side"]);
});

test("successive merges of one branch meet its continuing history at the shared parent", () => {
  const state = {main: "newer"};
  const [, , older] = graphRows([
    commit("newer", "older", "tip"), commit("tip", "shared"), commit("older", "base", "shared"),
  ], state);
  assert.deepEqual(older.incoming, [0, 1]);
  assert.deepEqual(older.ends.map(({target}) => target), [0, 0.5]);
  assert.equal(state.columns, 2);

  const [shared, first, base] = graphRows([
    commit("shared", "first"), commit("first", "base"), commit("base"),
  ], state);
  assert.equal(shared.column, 1);
  assert.deepEqual(shared.incoming, [0, 1, 0.5]);
  assert.deepEqual(shared.converging, [0.5]);
  assert.deepEqual(first.incoming, [0, 1]);
  assert.deepEqual(first.ends, [{target: 0, outside: false}]);
  assert.deepEqual(base.incoming, [0]);
});

function mockGraphDocument(t) {
  globalThis.document = {
    createElement() {
      return {style: {}, children: [], setAttribute() {}, append(child) { this.children.push(child); }};
    },
  };
  t.after(() => { delete globalThis.document; });
}

test("a fork takes the base colour and a merge takes the incoming branch colour at every depth", (t) => {
  mockGraphDocument(t);
  const cells = graphCells([
    commit("main", "base", "trunk"), commit("trunk", "start", "topic"),
    commit("topic", "start"), commit("start", "base"), commit("base"),
  ], {main: "main"}, false, new Set());
  const [main, trunk, topic, start] = cells;
  const bend = (cell) => cell.children.find((part) => part.className.startsWith("join ")).className;
  assert.equal(bend(main), "join lane-1");  // Merge trunk into main.
  assert.equal(bend(trunk), "join lane-2"); // Merge topic into trunk.
  assert.equal(bend(topic), "join lane-1"); // Fork topic from trunk.
  assert.equal(bend(start), "join lane-0"); // Fork trunk from main.
});

test("merges from main and a new branch use coral even when they share the same parent", (t) => {
  mockGraphDocument(t);
  const open = new Set(["courses", "docs", "deploy", "start", "notes"]);
  const cells = graphCells([
    commit("courses", "start", "main"), commit("docs", "notes", "main"), commit("deploy", "main"),
    commit("main", "base", "feature"), commit("feature", "base"), commit("start", "base"),
    commit("notes", "base"), commit("base"),
  ], {main: "main"}, false, open);
  const joins = cells.slice(0, 4).flatMap((cell) => cell.children).filter((part) => part.className.startsWith("join "));
  assert.deepEqual(joins.map((part) => part.className), [
    "join lane-0", "join lane-0 gap-left", "join lane-0", "join early lane-0 gap-right", "join lane-1",
  ]);
  const vertex = cells[2].children.find((part) => part.className.startsWith("vertex "));
  assert.equal(vertex.style.gridColumn, "9 / span 1");
  assert.doesNotMatch(vertex.className, /\blane-0\b/);
});

test("a merge reaching across an occupied column follows its source branch across pages", (t) => {
  mockGraphDocument(t);
  const state = {main: "head"};
  const open = new Set(["open"]);
  const [, , merge] = graphCells([
    commit("head", "merge", "trunk"), commit("trunk", "start", "shared"), commit("merge", "base", "shared"),
  ], state, false, open, "shared");
  assert.ok(merge.children.some((part) => part.className === "join lane-2 gap-right"));
  const [middle, shared] = graphCells([
    commit("open", "base"), commit("shared", "start"), commit("start", "base"), commit("base"),
  ], state, false, open);
  const rails = [merge, middle, shared].map((cell) =>
    cell.children.find((part) => part.style.gridColumn === "4 / span 1"));
  assert.deepEqual(rails.map((part) => part.className), [
    "rail outgoing lane-2", "rail through lane-2", "rail incoming early lane-2",
  ]);
  assert.ok(shared.children.some((part) => part.className === "join early lane-2 gap-left"));
});

test("a branch from an older main commit follows that commit even through a temporary lane", (t) => {
  mockGraphDocument(t);
  const state = {main: "head"};
  const open = new Set(["topic"]);
  const [topic, head] = graphCells([commit("topic", "base"), commit("head", "middle")], state, false, open);
  const [middle, base] = graphCells([commit("middle", "base"), commit("base")], state, false, open);
  for (const cell of [topic, head, middle, base]) {
    const rail = cell.children.find((part) => part.style.gridColumn === "5 / span 1" && part.className.startsWith("rail"));
    assert.match(rail.className, /\blane-0\b/);
  }
  assert.ok(base.children.some((part) => part.className === "join lane-0"));
  assert.ok(topic.children.some((part) => part.className === "vertex lane-2"));
});

test("a fork and a merge from older main commits are coral before those commits load", (t) => {
  mockGraphDocument(t);
  const state = {main: "head", mainParents: ["base", "release"]};
  const [fork, merge] = graphCells([
    commit("fork", "base"), commit("sync", "start", "release"),
  ], state, false, new Set(["fork", "sync", "start"]));
  assert.ok(fork.children.some((part) => part.className === "rail outgoing lane-0"));
  assert.ok(merge.children.some((part) => part.className === "join lane-0"));
  assert.ok(merge.children.some((part) => part.className === "rail outgoing lane-0"));
  assert.ok(merge.children.some((part) => part.className === "rail outgoing lane-3"));
});

test("a comparison keeps the colour of the excluded mainline parent", (t) => {
  mockGraphDocument(t);
  const state = {main: "base", mainParents: ["base"]};
  const [tip] = graphCells([commit("tip", "base")], state, true, new Set(["tip"]));
  assert.deepEqual(tip.children.map((part) => part.className), ["rail boundary lane-0", "vertex lane-2"]);
});

test("a merge draws both bends when it reuses a lane that ends on its row", (t) => {
  mockGraphDocument(t);
  const [, , merge] = graphCells([
    commit("stale", "merge"), commit("head", "merge"), commit("merge", "base", "side"),
  ], {main: "head"}, false, new Set());
  const parts = merge.children.map((part) => part.className);
  assert.ok(parts.includes("rail outgoing lane-1"));
  assert.ok(parts.includes("join early lane-0"));
  assert.ok(parts.includes("join lane-1"));
});

test("an octopus merge connects a nested merge arriving from a side lane to its vertex", (t) => {
  mockGraphDocument(t);
  const cells = graphCells([
    commit("octopus", "base", "first", "nested"), commit("first", "base"),
    commit("nested", "start", "inner"), commit("inner", "start"), commit("start", "base"), commit("base"),
  ], {main: "octopus"}, false, new Set());
  const parts = cells[2].children.map((part) => part.className);
  assert.ok(parts.includes("join early lane-1"));
  assert.ok(parts.includes("rail stem lane-1"));
  assert.ok(parts.includes("vertex lane-1"));
  assert.ok(parts.includes("rail outgoing lane-2"));
});

test("commit details link every matching branch and tag, including after a refresh", async (t) => {
  const fields = new Map();
  const info = {
    dataset: {},
    append(label, value) { fields.set(label.children[0], value); },
    querySelectorAll() { return [...fields.keys()].map((key) => ({remove: () => fields.delete(key)})); },
  };
  const project = {name: "project", slug: "fixture/project"};
  const article = {dataset: {...project, sha: "tip"}, querySelector: () => info};
  const dialog = {open: true, firstElementChild: article, addEventListener() {}};
  globalThis.document = {
    getElementById: () => dialog,
    createElement() {
      return {
        children: [],
        append(...parts) { this.children.push(...parts); },
        hasChildNodes() { return this.children.length > 0; },
      };
    },
  };
  t.after(() => { delete globalThis.document; });
  const {updateCommitRefs} = await import("./static/details.js");
  function links(label) {
    const list = fields.get(label).children[0].children[0];
    return list.children.filter((node) => node.href).map((node) => [node.children[0], node.href]);
  }
  const repo = {...project, branches: {main: "tip", "fix/#5": "tip", other: "base"}, tags: {main: "tip", v1: "tip"}};
  updateCommitRefs([repo]);
  assert.deepEqual(links("Branches"), [
    ["fix/#5", "https://github.com/fixture/project/tree/fix/%235"],
    ["main", "https://github.com/fixture/project/tree/main"],
  ]);
  assert.deepEqual(links("Tags"), [
    ["main", "https://github.com/fixture/project/releases/tag/main"],
    ["v1", "https://github.com/fixture/project/releases/tag/v1"],
  ]);
  updateCommitRefs([{...repo, tags: {v1: "base"}}]);
  assert.deepEqual([...fields.keys()], ["Branches"]);
  updateCommitRefs([{...project, branches: {main: "base"}, tags: {}}]);
  assert.equal(fields.size, 0);
});
