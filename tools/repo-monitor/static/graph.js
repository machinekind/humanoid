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
  const lanes = state.lanes ??= [];
  const joins = state.joins ??= new Map();
  return commits.map((commit) => {
    const incoming = [];
    lanes.forEach((sha, index) => {
      if (sha) incoming.push(index);
    });
    const main = commit.sha === state.main;
    const waiting = incoming.filter((index) => lanes[index] === commit.sha);
    const column = main ? 0 : waiting[0] ?? vacant(lanes, state.main ? 1 : 0);
    for (const index of waiting) lanes[index] = null;
    const converging = waiting.filter((index) => index !== column);
    for (const [gap, sha] of joins) {
      incoming.push(gap);
      if (sha === commit.sha) {
        converging.push(gap);
        joins.delete(gap);
      }
    }

    const parents = commit.parents.map((sha, index) => {
      if (visible && !visible.has(sha)) return null;
      const existing = lanes.indexOf(sha);
      // When the merged branch continued past this parent, run the merge
      // edge in the gap beside its lane until both reach the parent vertex.
      if (index > 0 && existing >= 0 && existing !== column) {
        const gap = existing + (existing < column ? 0.5 : -0.5);
        if (!joins.has(gap) || joins.get(gap) === sha) {
          joins.set(gap, sha);
          return gap;
        }
      }
      if (existing >= 0 && !(main && index === 0)) return existing;
      // A newer branch can point to the main tip before its row arrives.
      if (sha === state.main) {
        lanes[0] = sha;
        return 0;
      }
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

  // Whole lanes occupy odd grid columns. Half steps use the gaps between them.
  function draw(name, lane, other = lane) {
    const part = document.createElement("span");
    part.className = name + " lane-" + Math.ceil(lane) % 4;
    if (lane !== other && !Number.isInteger(lane)) {
      part.className += lane < other ? " gap-left" : " gap-right";
    }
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
      // Separate the two bends when a parent leaves on the same side.
      const overlap = ends.some(({target}) => Math.sign(target - column) === Math.sign(lane - column));
      draw(overlap ? "rail incoming early" : "rail incoming", lane);
      draw(overlap ? "join early" : "join", lane, column);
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
    } else if (target === column || converging.includes(target) || !incoming.includes(target)) {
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
