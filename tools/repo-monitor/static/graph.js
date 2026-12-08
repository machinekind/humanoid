// A lane tracks the SHA of a parent still to be drawn on this page.
const NS = "http://www.w3.org/2000/svg";
const HEIGHT = 48;
const CENTER = HEIGHT / 2;
const x = (lane) => 11 + lane * 16;

function shape(name, attributes) {
  const node = document.createElementNS(NS, name);
  for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
  return node;
}

function title(text) {
  const node = shape("title", {});
  node.textContent = text;
  return node;
}

function edge(from, y1, to, y2, color, outsideParent) {
  const mid = (y1 + y2) / 2;
  const path = shape("path", {
    d: `M${x(from)} ${y1} C${x(from)} ${mid},${x(to)} ${mid},${x(to)} ${y2}`,
    class: `edge lane-${color % 5}${outsideParent ? " boundary" : ""}`,
    "vector-effect": "non-scaling-stroke",
  });
  if (outsideParent) path.append(title("Parent outside this view: " + outsideParent));
  return path;
}

export function graphCells(commits) {
  const visible = new Set(commits.map((commit) => commit.sha));
  const cells = [];
  let lanes = [];
  let nextColor = 0;
  let maxLanes = 1;

  for (const commit of commits) {
    const parents = commit.parents.map((sha) => sha.slice(0, 8)).join(", ");
    const label = parents ? `Parents: ${parents}` : "Root commit";
    const svg = shape("svg", {preserveAspectRatio: "none", role: "img", "aria-label": label});
    svg.append(title(label));

    let column = lanes.findIndex((lane) => lane.sha === commit.sha);
    if (column === -1) column = lanes.length;
    const color = lanes[column]?.color ?? nextColor++;
    // Replace this commit's lane with visible parents that have no lane yet.
    const next = lanes.filter((_, index) => index !== column);
    let parentColumn = column;
    for (const [index, sha] of commit.parents.entries()) {
      if (visible.has(sha) && !next.some((lane) => lane.sha === sha)) {
        next.splice(parentColumn++, 0, {sha, color: index === 0 ? color : nextColor++});
      }
    }

    for (const [index, lane] of lanes.entries()) {
      if (index === column) svg.append(edge(column, 0, column, CENTER, color));
      else svg.append(edge(index, 0, next.indexOf(lane), HEIGHT, lane.color));
    }
    let nextStubColumn = Math.max(next.length, column + 1);
    for (const sha of commit.parents) {
      const target = next.findIndex((lane) => lane.sha === sha);
      if (target !== -1) {
        svg.append(edge(column, CENTER, target, HEIGHT, next[target].color));
      } else {
        // End the edge on this row when the parent is outside the visible range.
        const stub = commit.parents.length === 1 ? column : nextStubColumn++;
        svg.append(edge(column, CENTER, stub, HEIGHT - 7, color, sha));
      }
    }
    svg.append(shape("path", {
      d: `M${x(column)} ${CENTER}h0.001`, "stroke-linecap": "round", class: `vertex lane-${color % 5}`,
      "vector-effect": "non-scaling-stroke",
    }));
    maxLanes = Math.max(maxLanes, lanes.length, next.length, nextStubColumn);
    lanes = next;
    cells.push(svg);
  }
  const width = x(maxLanes);
  for (const svg of cells) {
    svg.setAttribute("viewBox", `0 0 ${width} ${HEIGHT}`);
    svg.setAttribute("width", width);
  }
  return cells;
}
