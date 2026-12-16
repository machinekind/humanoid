// The first column waits for the main line until its first commit arrives.
const MAIN = Symbol("main line");

// A lane keeps its column until its pending parent arrives, even across pages.
function vacant(lanes, start = 0) {
  let index = start;
  while (lanes[index]) index++;
  return index;
}

// state.main names the first commit of the main line, which keeps the first
// column. Several lanes can wait for one commit and converge on its row.
export function graphRows(commits, state, limited) {
  const visible = limited && new Set(commits.map((commit) => commit.sha));
  const lanes = state.lanes ??= state.main ? [MAIN] : [];
  return commits.map((commit) => {
    const incoming = [];
    lanes.forEach((sha, index) => {
      if (sha && sha !== MAIN) incoming.push(index);
    });
    const main = commit.sha === state.main;
    if (main && lanes[0] === MAIN) lanes[0] = commit.sha;
    const waiting = incoming.filter((index) => lanes[index] === commit.sha);
    const column = main ? 0 : waiting[0] ?? vacant(lanes);
    for (const index of waiting) lanes[index] = null;
    const converging = waiting.filter((index) => index !== column);

    // Continue the first parent straight down. A known parent joins its
    // existing lane, except that the main line always keeps its column.
    const parents = commit.parents.map((sha, index) => {
      if (visible && !visible.has(sha)) return null;
      const existing = lanes.indexOf(sha);
      if (existing >= 0 && !(main && index === 0)) return existing;
      const target = index === 0 ? column : vacant(lanes, column + 1);
      lanes[target] = sha;
      return target;
    });
    if (main) state.main = parents[0] == null ? null : commit.parents[0];

    // A cut edge must end on this row without reserving a future lane.
    let width = lanes.length;
    const ends = parents.map((target) => {
      if (target !== null) return {target, outside: false};
      return {target: parents.length === 1 ? column : width++, outside: true};
    });
    state.columns = Math.max(state.columns || 0, width);
    while (lanes.length && !lanes.at(-1)) lanes.pop();
    return {column, incoming, converging, ends};
  });
}

function graphCell(commit, {column, incoming, converging, ends}, merged) {
  const graph = document.createElement("div");
  graph.className = "graph";
  graph.setAttribute("role", "img");
  const parents = commit.parents.map((sha) => sha.slice(0, 8)).join(", ");
  graph.title = (parents ? "Parents: " + parents : "Root commit") + (merged ? "" : ". Not on the default branch.");
  graph.setAttribute("aria-label", graph.title);

  // Lanes occupy odd columns. Even columns carry horizontal connections.
  function draw(name, lane, other = lane) {
    const part = document.createElement("span");
    part.className = name + " lane-" + lane % 4;
    const start = 2 * Math.min(lane, other) + 1;
    const span = 2 * Math.abs(lane - other) + 1;
    part.style.gridColumn = start + " / span " + span;
    graph.append(part);
    return part;
  }

  for (const lane of incoming) {
    if (lane === column) {
      draw("rail incoming", lane);
    } else if (converging.includes(lane)) {
      draw("rail incoming", lane);
      draw("join", lane, column);
    } else if (ends.some(({target}) => target === lane)) {
      draw("rail", lane);
    } else {
      draw("rail through", lane);
    }
  }
  for (const [index, {target, outside}] of ends.entries()) {
    if (column !== target) draw("join", target, column);
    if (outside) {
      draw("rail boundary", target).title = "Parent outside this view: " + commit.parents[index];
    } else if (target === column || !incoming.includes(target)) {
      draw("rail outgoing", target);
    }
  }
  draw("vertex", column).textContent = merged ? "•" : "○";
  return graph;
}

// Commits outside the default branch get a hollow vertex.
export function graphCells(commits, state, limited, unmerged) {
  return graphRows(commits, state, limited).map((row, i) =>
    graphCell(commits[i], row, !unmerged.has(commits[i].sha)));
}
