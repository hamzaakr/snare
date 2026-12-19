// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Hamza A.

/**
 * Small deterministic force-directed layout for the attack graph.
 *
 * Nodes push each other apart, edges pull their ends together and a weak
 * gravity keeps disconnected parts on screen. A final pass removes box
 * overlaps, since nodes are wide labelled pills rather than dots.
 * Same input always gives the same picture (no randomness).
 */

export type LayoutNode = { id: string; group: string };
export type LayoutEdge = { source: string; target: string };
export type Point = { x: number; y: number };

type Options = {
  width: number;
  height: number;
  /** Preferred edge length in px. */
  linkDistance?: number;
  iterations?: number;
};

export function forceLayout(
  nodes: LayoutNode[],
  edges: LayoutEdge[],
  { width, height, linkDistance = 160, iterations = 300 }: Options,
): Map<string, Point> {
  const n = nodes.length;
  const pos = new Map<string, Point>();
  if (n === 0) return pos;

  const index = new Map(nodes.map((node, i) => [node.id, i]));
  const xs = new Float64Array(n);
  const ys = new Float64Array(n);

  // Start on a golden-angle spiral, grouped by kind, so the result is stable.
  const order = nodes
    .map((node, i) => ({ i, group: node.group, id: node.id }))
    .sort((a, b) =>
      a.group === b.group
        ? a.id.localeCompare(b.id)
        : a.group.localeCompare(b.group),
    );
  const golden = Math.PI * (3 - Math.sqrt(5));
  order.forEach(({ i }, k) => {
    const r = linkDistance * 0.6 * Math.sqrt(k + 0.5);
    xs[i] = Math.cos(k * golden) * r;
    ys[i] = Math.sin(k * golden) * r;
  });

  const links: [number, number][] = [];
  const degree = new Float64Array(n);
  for (const e of edges) {
    const s = index.get(e.source);
    const t = index.get(e.target);
    if (s === undefined || t === undefined || s === t) continue;
    links.push([s, t]);
    degree[s] += 1;
    degree[t] += 1;
  }

  const k2 = linkDistance * linkDistance;
  // Repulsion only acts nearby; unlimited range flings loose chains far away.
  const reach2 = (linkDistance * 3) ** 2;
  const dx = new Float64Array(n);
  const dy = new Float64Array(n);
  let temp = linkDistance * 2;
  const cool = temp / (iterations + 1);

  for (let it = 0; it < iterations; it++) {
    dx.fill(0);
    dy.fill(0);
    // Repulsion between every pair (n is at most a few hundred here).
    for (let i = 0; i < n; i++) {
      for (let j = i + 1; j < n; j++) {
        let ddx = xs[i] - xs[j];
        let ddy = ys[i] - ys[j];
        let d2 = ddx * ddx + ddy * ddy;
        if (d2 < 0.01) {
          ddx = (i - j) * 0.1;
          ddy = 0.1;
          d2 = ddx * ddx + ddy * ddy;
        }
        if (d2 > reach2) continue;
        const f = k2 / d2;
        dx[i] += ddx * f;
        dy[i] += ddy * f;
        dx[j] -= ddx * f;
        dy[j] -= ddy * f;
      }
    }
    // Attraction along edges, softened for hubs so they do not collapse.
    for (const [s, t] of links) {
      const ddx = xs[s] - xs[t];
      const ddy = ys[s] - ys[t];
      const d = Math.sqrt(ddx * ddx + ddy * ddy) || 0.01;
      const f = d / linkDistance;
      const ws = 1 / Math.sqrt(degree[s]);
      const wt = 1 / Math.sqrt(degree[t]);
      dx[s] -= ddx * f * ws;
      dy[s] -= ddy * f * ws;
      dx[t] += ddx * f * wt;
      dy[t] += ddy * f * wt;
    }
    // Gravity toward the centre keeps islands close. It is weaker sideways so
    // the graph spreads into a wide shape that fits a wide canvas.
    for (let i = 0; i < n; i++) {
      dx[i] -= xs[i] * 0.06;
      dy[i] -= ys[i] * 0.22;
      const len = Math.sqrt(dx[i] * dx[i] + dy[i] * dy[i]) || 1;
      const step = Math.min(len, temp);
      xs[i] += (dx[i] / len) * step;
      ys[i] += (dy[i] / len) * step;
    }
    temp = Math.max(temp - cool, 1);
  }

  // Remove overlaps between node boxes.
  const gapW = width + 16;
  const gapH = height + 14;
  for (let pass = 0; pass < 60; pass++) {
    let moved = false;
    for (let i = 0; i < n; i++) {
      for (let j = i + 1; j < n; j++) {
        const ox = gapW - Math.abs(xs[i] - xs[j]);
        const oy = gapH - Math.abs(ys[i] - ys[j]);
        if (ox <= 0 || oy <= 0) continue;
        moved = true;
        if (ox / gapW < oy / gapH) {
          const push = (ox / 2) * (xs[i] >= xs[j] ? 1 : -1);
          xs[i] += push;
          xs[j] -= push;
        } else {
          const push = (oy / 2) * (ys[i] >= ys[j] ? 1 : -1);
          ys[i] += push;
          ys[j] -= push;
        }
      }
    }
    if (!moved) break;
  }

  nodes.forEach((node, i) => {
    pos.set(node.id, { x: xs[i], y: ys[i] });
  });
  return pos;
}
