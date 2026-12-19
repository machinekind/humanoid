// A lane keeps its column until its pending parent arrives, even across pages.
function vacant(lanes, start = 0) {
  let index = start;
  while (lanes[index]) index++;
  return index;
}

// Several merges on the default branch can appear before their side branches.
// Prefer the branch that appears first when they compete for the second column.
function featureOrder(commits, main, unmerged) {
  const order = [];
  for (const {sha, parents} of commits) {
    if (sha === main) main = parents[0];
    else if (!unmerged.has(sha)) order.push(sha);
  }
  return order;
}

// state.main follows the first parents of the default branch. The extra SHA
// after this page lets a feature continue straight into the next page.
export function graphRows(commits, state, limited, unmerged = new Set(), next) {
  const visible = limited && new Set(commits.map((commit) => commit.sha));
  const lanes = state.lanes ??= [];
  const joins = state.joins ??= new Map();
  const preferred = state.preferred ??= new Map();
  // A null tip means the default line has ended. Its column stays reserved.
  const anchored = state.main !== undefined;
  const features = anchored ? featureOrder(commits, state.main, unmerged) : [];
  let featureIndex = 0;
  return commits.map((commit) => {
    const incoming = [];
    lanes.forEach((sha, index) => {
      if (sha) incoming.push(index);
    });
    const main = commit.sha === state.main;
    const open = unmerged.has(commit.sha);
    const feature = anchored && !main && !open;
    if (feature) featureIndex++;
    const nextFeature = features[featureIndex] ?? next;
    const waiting = incoming.filter((index) => lanes[index] === commit.sha);
    for (const index of waiting) lanes[index] = null;
    let column;
    if (main) column = 0;
    else if (feature) column = vacant(lanes, preferred.get(commit.sha) ?? 1);
    else column = waiting[0] ?? vacant(lanes, open ? 2 : 0);
    preferred.delete(commit.sha);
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
      if (sha === state.main && existing < 0) {
        lanes[0] = sha;
        return 0;
      }
      // Follow first parents straight down at every level. A merged branch
      // starts to the right of the line that merged it. Open work reaching
      // the same parent first must not pull the merged history to the right.
      const start = index === 0 ? column : column + 1;
      const earlier = preferred.get(sha);
      if ((main || feature) && (earlier === undefined || (index === 0 && start < earlier))) {
        preferred.set(sha, start);
      }
      const fromOpen = (main || feature) && existing > 0 && earlier === undefined;
      if (!lanes[start] && (fromOpen || (index === 0 && existing > column))) {
        lanes[start] = sha;
        return start;
      }
      // When the merged branch continued past this parent, run the merge
      // edge in the gap beside its lane until both reach the parent vertex.
      if (index > 0 && existing >= 0 && existing !== column) {
        const gap = existing + (existing < column ? 0.5 : -0.5);
        if (!joins.has(gap) || joins.get(gap) === sha) {
          joins.set(gap, sha);
          return gap;
        }
      }
      if (existing >= 0) return existing;
      const defer = main && index > 0 && nextFeature && sha !== nextFeature;
      const target = vacant(lanes, defer ? 2 : start);
      lanes[target] = sha;
      return target;
    });
    if (main) state.main = parents[0] == null ? null : commit.parents[0];

    // A cut edge must end on this row without reserving a future lane.
    let width = Math.max(lanes.length, column + 1);
    const ends = parents.map((target) => {
      if (target !== null) return {target, outside: false};
      return {target: parents.length === 1 ? column : width++, outside: true};
    });
    state.columns = Math.max(state.columns || 0, width);
    while (lanes.length && !lanes.at(-1)) lanes.pop();
    return {column, incoming, converging, ends};
  });
}

function laneClass(column) {
  return "lane-" + (column === 0 ? 0 : 1 + (column - 1) % 3);
}

function graphCell(commit, {column, incoming, converging, ends}, merged, sources, edges) {
  const graph = document.createElement("div");
  graph.className = "graph";
  graph.setAttribute("role", "img");
  const parents = commit.parents.map((sha) => sha.slice(0, 8)).join(", ");
  graph.title = (parents ? "Parents: " + parents : "Root commit") + (merged ? "" : ". Not on the default branch.");
  graph.setAttribute("aria-label", graph.title);

  const colour = laneClass(column);
  // Whole lanes occupy odd grid columns. Half steps use the gaps between them.
  function draw(name, lane, {to = lane, edge} = {}) {
    const part = document.createElement("span");
    part.className = name + " " + (edge?.colour ?? colour);
    edge?.parts?.push(part);
    if (lane !== to && !Number.isInteger(lane)) {
      part.className += lane < to ? " gap-left" : " gap-right";
    }
    const start = 2 * Math.min(lane, to) + 1;
    const span = 2 * Math.abs(lane - to) + 1;
    part.style.gridColumn = start + " / span " + span;
    graph.append(part);
    return part;
  }

  let earlyJoin = false;
  for (const lane of incoming) {
    const edge = edges.get(lane);
    if (lane !== column && !converging.includes(lane)) {
      const connected = ends.some(({target}) => target === lane);
      draw(connected ? "rail" : "rail through", lane, {edge});
      continue;
    }

    // A parent below the previous page may arrive in a different column
    // from the one reserved for its edge. Finish the entire edge in its colour.
    if (edge?.parts && edge.colour !== colour) {
      for (const part of edge.parts) part.className = part.className.replace(edge.colour, colour);
    }
    edges.delete(lane);
    if (lane === column) {
      draw("rail incoming", lane);
    } else {
      // Separate the two bends when a parent leaves on the same side.
      const overlap = ends.some(({target}) => Math.sign(target - column) === Math.sign(lane - column));
      earlyJoin ||= overlap;
      draw(overlap ? "rail incoming early" : "rail incoming", lane);
      draw(overlap ? "join early" : "join", lane, {to: column});
    }
  }
  // A feature can arrive entirely from side lanes. Connect the upper bend
  // to the vertex when there is no vertical line in its own column.
  if (earlyJoin && !incoming.includes(column)) draw("rail stem", column);
  for (const [index, {target, outside}] of ends.entries()) {
    // Git lists parents below their children. The parent supplies the
    // colour at a fork and on each branch brought in by a merge.
    const edge = edges.get(target) ?? sources.get(commit.parents[index]) ??
      {colour: laneClass(index === 0 ? column : target)};
    if (!outside) edges.set(target, edge);
    if (column !== target) draw("join", target, {to: column, edge});
    if (outside) {
      draw("rail boundary", target, {edge}).title = "Parent outside this view: " + commit.parents[index];
    } else if (target === column || converging.includes(target) || !incoming.includes(target)) {
      draw("rail outgoing", target, {edge});
    }
  }
  draw("vertex", column).textContent = merged ? "•" : "○";
  return graph;
}

// Commits outside the default branch get a hollow vertex.
export function graphCells(commits, state, limited, unmerged, next) {
  const rows = graphRows(commits, state, limited, unmerged, next);
  const sources = new Map(commits.map(({sha}, i) => [sha, {colour: laneClass(rows[i].column)}]));
  for (const sha of state.mainParents ?? []) sources.set(sha, {colour: laneClass(0)});
  // Only keep references to strokes whose source column is still unknown.
  state.lanes.forEach((sha, lane) => {
    if (sha && !sources.has(sha)) sources.set(sha, {colour: laneClass(lane), parts: []});
  });
  const edges = state.edges ??= new Map();
  return rows.map((row, i) => graphCell(commits[i], row, !unmerged.has(commits[i].sha), sources, edges));
}
