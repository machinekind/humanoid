import assert from "node:assert/strict";
import test from "node:test";

import {graphCells, graphRows} from "./static/graph.js";

const commit = (sha, ...parents) => ({sha, parents});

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
  ], state);
  assert.deepEqual(rows.map((row) => row.column), [1, 0, 0, 0]);
  assert.deepEqual(rows[0].incoming, []);
  assert.deepEqual(rows[1].incoming, [1]);
  assert.deepEqual(rows[3].converging, [1]);
  assert.equal(state.main, null);
  assert.deepEqual(state.lanes, []);
});

test("a branch based on a merge at the main tip turns into the first column before the merge", () => {
  const state = {main: "merge"};
  const [tip] = graphRows([commit("new", "merge")], state);
  assert.equal(tip.column, 1);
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

test("a merge draws both bends when it reuses a lane that ends on its row", (t) => {
  globalThis.document = {
    createElement() {
      return {style: {}, children: [], setAttribute() {}, append(child) { this.children.push(child); }};
    },
  };
  t.after(() => { delete globalThis.document; });

  const [, , merge] = graphCells([
    commit("stale", "merge"), commit("head", "merge"), commit("merge", "base", "side"),
  ], {main: "head"}, false, new Set());
  const parts = merge.children.map((part) => part.className);
  assert.ok(parts.includes("rail outgoing lane-1"));
  assert.ok(parts.includes("join early lane-1"));
  assert.ok(parts.includes("join lane-1"));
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
