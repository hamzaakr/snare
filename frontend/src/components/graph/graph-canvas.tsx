// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Hamza A.

"use client";

import {
  Background,
  Controls,
  type Edge,
  Handle,
  MarkerType,
  type Node,
  type NodeProps,
  Position,
  ReactFlow,
  useEdgesState,
  useNodesInitialized,
  useNodesState,
  useReactFlow,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import {
  CircleHelpIcon,
  GlobeIcon,
  KeyRoundIcon,
  MousePointerClickIcon,
  ServerIcon,
  ShieldAlertIcon,
  SwordsIcon,
} from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import type { GraphNodeKind, GraphPayload } from "@/client/types.gen";
import { forceLayout } from "./force-layout";

const KIND: Record<GraphNodeKind, { icon: typeof GlobeIcon; color: string }> = {
  actor: { icon: MousePointerClickIcon, color: "var(--cls-agent)" },
  src_ip: { icon: GlobeIcon, color: "var(--cls-human)" },
  decoy: { icon: ShieldAlertIcon, color: "var(--sev-medium)" },
  credential: { icon: KeyRoundIcon, color: "var(--sev-high)" },
  technique: { icon: SwordsIcon, color: "var(--sev-critical)" },
  asset: { icon: ServerIcon, color: "var(--cls-unknown)" },
};

type NodeData = { label: string; kind: GraphNodeKind };

function DecoyNode({ data }: NodeProps<Node<NodeData>>) {
  const meta = KIND[data.kind] ?? {
    icon: CircleHelpIcon,
    color: "var(--muted)",
  };
  const Icon = meta.icon;
  return (
    <div
      className="flex items-center gap-2 rounded-md border bg-card px-2.5 py-1.5 text-xs"
      style={{
        borderLeft: `3px solid ${meta.color}`,
        width: W,
        height: H,
      }}
      title={data.label}
    >
      <Handle
        type="target"
        position={Position.Left}
        className="!opacity-0"
        isConnectable={false}
      />
      <Icon className="size-3.5 shrink-0" style={{ color: meta.color }} />
      <span className="min-w-0 truncate">{data.label}</span>
      <Handle
        type="source"
        position={Position.Right}
        className="!opacity-0"
        isConnectable={false}
      />
    </div>
  );
}

const nodeTypes = { decoy: DecoyNode };
/** Fixed node box so the layout spaces nodes by their real size. */
const W = 160;
const H = 28;

function layout(graph: GraphPayload): {
  nodes: Node<NodeData>[];
  edges: Edge[];
} {
  const pos = forceLayout(
    graph.nodes.map((n) => ({ id: n.id, group: n.kind })),
    graph.edges,
    { width: W, height: H, linkDistance: 120 },
  );
  const nodes = graph.nodes.map((n): Node<NodeData> => {
    const p = pos.get(n.id) ?? { x: 0, y: 0 };
    return {
      id: n.id,
      type: "decoy",
      position: { x: p.x - W / 2, y: p.y - H / 2 },
      data: { label: n.label, kind: n.kind },
    };
  });
  // Edge labels only stay readable on small graphs; on big ones they hide the nodes.
  const labelled = graph.nodes.length <= 40;
  const edges = graph.edges.map((e): Edge => {
    const kind = e.kind.replace(/_/g, " ");
    const weight = e.weight ?? 1;
    const text = weight > 1 ? `${kind} x${weight}` : kind;
    return {
      id: e.id,
      source: e.source,
      target: e.target,
      type: "straight",
      // Moving dashes show the direction of the attack flow.
      animated: true,
      label: labelled ? text : undefined,
      ariaLabel: text,
      labelStyle: { fontSize: 10, fill: "var(--muted-foreground)" },
      labelBgStyle: { fill: "var(--background)" },
      // Fixed-size arrowheads: by default they grow with the edge width.
      markerEnd: {
        type: MarkerType.ArrowClosed,
        width: 14,
        height: 14,
        markerUnits: "userSpaceOnUse",
      },
      style: {
        stroke: "var(--muted-foreground)",
        strokeWidth: Math.min(1 + Math.log2(weight), 4),
        opacity: 0.6,
      },
    };
  });
  return { nodes, edges };
}

/** Fit the whole graph once node sizes are measured (the `fitView` prop can run too early). */
function FitWhenReady() {
  const ready = useNodesInitialized();
  const { fitView } = useReactFlow();
  const done = useRef(false);
  useEffect(() => {
    if (ready && !done.current) {
      done.current = true;
      void fitView({ padding: 0.05 });
    }
  }, [ready, fitView]);
  return null;
}

/** How long a full replay takes, whatever the number of links. */
const REPLAY_MS = 30000;

/** Edges in the order they were first seen; undated ones go last. */
function timeline(graph: GraphPayload) {
  return graph.edges
    .map((e) => ({
      id: e.id,
      source: e.source,
      target: e.target,
      at: e.first_seen_at ? Date.parse(e.first_seen_at) : Number.NaN,
    }))
    .sort((a, b) => {
      const an = Number.isNaN(a.at);
      const bn = Number.isNaN(b.at);
      if (an || bn) return an === bn ? a.id.localeCompare(b.id) : an ? 1 : -1;
      return a.at - b.at || a.id.localeCompare(b.id);
    });
}

export function GraphCanvas({
  graph,
  height = "32rem",
  replaying = false,
  onReplayEnd,
}: {
  graph: GraphPayload;
  height?: string;
  /** Play the attack back in time order: links and nodes appear as first seen. */
  replaying?: boolean;
  onReplayEnd?: () => void;
}) {
  const laid = useMemo(() => layout(graph), [graph]);
  const [nodes, setNodes, onNodesChange] = useNodesState(laid.nodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState(laid.edges);
  const order = useMemo(() => timeline(graph), [graph]);
  const [step, setStep] = useState(0);
  const endRef = useRef(onReplayEnd);
  endRef.current = onReplayEnd;
  // Read through a ref: the 15s data refresh rebuilds `order`, and that must
  // not restart a replay in progress.
  const orderRef = useRef(order);
  orderRef.current = order;
  useEffect(() => {
    if (!replaying) return;
    setStep(0);
    const total = orderRef.current.length;
    if (total === 0) {
      endRef.current?.();
      return;
    }
    const tick = Math.max(REPLAY_MS / total, 25);
    let i = 0;
    const timer = setInterval(() => {
      i += 1;
      setStep(i);
      if (i >= orderRef.current.length) {
        clearInterval(timer);
        endRef.current?.();
      }
    }, tick);
    return () => clearInterval(timer);
  }, [replaying]);
  // While replaying, hide what has not happened yet and highlight the newest link.
  const view = useMemo(() => {
    if (!replaying) return { nodes, edges, at: null as number | null };
    const seenEdges = new Set<string>();
    const seenNodes = new Set<string>();
    for (const e of order.slice(0, step)) {
      seenEdges.add(e.id);
      seenNodes.add(e.source);
      seenNodes.add(e.target);
    }
    const latest = step > 0 ? order[step - 1] : undefined;
    return {
      nodes: nodes.map((n) => ({ ...n, hidden: !seenNodes.has(n.id) })),
      edges: edges.map((e) =>
        e.id === latest?.id
          ? {
              ...e,
              hidden: false,
              style: {
                ...e.style,
                stroke: "var(--primary)",
                strokeWidth: 3,
                opacity: 1,
              },
            }
          : { ...e, hidden: !seenEdges.has(e.id) },
      ),
      at: latest && !Number.isNaN(latest.at) ? latest.at : null,
    };
  }, [replaying, nodes, edges, order, step]);
  useEffect(() => {
    // Data refreshes every 15s: keep where the user dragged existing boxes.
    setNodes((prev) => {
      const moved = new Map(prev.map((n) => [n.id, n.position]));
      return laid.nodes.map((n) => {
        const pos = moved.get(n.id);
        return pos ? { ...n, position: pos } : n;
      });
    });
    setEdges(laid.edges);
  }, [laid, setNodes, setEdges]);
  return (
    <div
      className="graph-canvas relative w-full rounded-md border"
      style={{ height }}
    >
      {replaying && (
        <div className="pointer-events-none absolute top-3 right-3 z-10 rounded-md border bg-card/90 px-3 py-1.5 font-mono text-xs tabular-nums">
          {view.at ? new Date(view.at).toLocaleString() : "starting…"}
          <span className="ml-3 text-muted-foreground">
            {step} / {order.length} links
          </span>
        </div>
      )}
      <ReactFlow
        nodes={view.nodes}
        edges={view.edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        nodeTypes={nodeTypes}
        fitView
        minZoom={0.05}
        fitViewOptions={{ padding: 0.05 }}
        nodesConnectable={false}
        proOptions={{ hideAttribution: true }}
      >
        <Background gap={20} />
        <Controls showInteractive={false} />
        <FitWhenReady />
      </ReactFlow>
    </div>
  );
}

export function GraphLegend({
  hidden,
  onToggle,
}: {
  hidden?: Set<GraphNodeKind>;
  onToggle?: (kind: GraphNodeKind) => void;
} = {}) {
  return (
    <div className="flex flex-wrap gap-1.5 text-xs text-muted-foreground">
      {(Object.keys(KIND) as GraphNodeKind[]).map((k) => {
        const off = hidden?.has(k) ?? false;
        return (
          <button
            key={k}
            type="button"
            disabled={!onToggle}
            aria-pressed={!off}
            title={
              off
                ? `Show ${k.replace("_", " ")}`
                : `Hide ${k.replace("_", " ")}`
            }
            onClick={() => onToggle?.(k)}
            className="inline-flex items-center gap-1.5 rounded-md border px-2 py-1 transition-opacity hover:bg-accent disabled:cursor-default disabled:border-transparent disabled:px-0 disabled:hover:bg-transparent"
            style={{ opacity: off ? 0.4 : 1 }}
          >
            <span
              className="size-2 rounded-full"
              style={{
                backgroundColor: off ? "transparent" : KIND[k].color,
                outline: `1px solid ${KIND[k].color}`,
              }}
            />
            <span className={off ? "line-through" : undefined}>
              {k.replace("_", " ")}
            </span>
          </button>
        );
      })}
    </div>
  );
}

/** Number property of a node, or 0. */
function num(node: GraphPayload["nodes"][number], key: string): number {
  const v = node.properties?.[key];
  return typeof v === "number" ? v : 0;
}

/** Actor node ids, most dangerous first (malicious score, then event count). */
export function rankActors(graph: GraphPayload): GraphPayload["nodes"] {
  return graph.nodes
    .filter((n) => n.kind === "actor")
    .sort(
      (a, b) =>
        num(b, "malicious") - num(a, "malicious") ||
        num(b, "event_count") - num(a, "event_count") ||
        a.id.localeCompare(b.id),
    );
}

/**
 * Keep only the kinds not hidden and, if actors are picked, what they reach.
 * `actors` null means every actor.
 */
export function filterGraph(
  graph: GraphPayload,
  hidden: Set<GraphNodeKind>,
  actors: string[] | null,
): GraphPayload {
  let keep = new Set(graph.nodes.map((n) => n.id));
  if (actors) {
    // Follow arrows forward from each actor, and back to the IPs it used.
    const out = new Map<string, string[]>();
    for (const e of graph.edges) {
      if (!out.has(e.source)) out.set(e.source, []);
      out.get(e.source)?.push(e.target);
    }
    const starts = new Set(actors);
    const reach = new Set(actors);
    const queue = [...actors];
    while (queue.length) {
      const cur = queue.shift() as string;
      for (const nxt of out.get(cur) ?? []) {
        if (reach.has(nxt)) continue;
        // Other actors are only kept when they are picked too.
        if (nxt.startsWith("actor:") && !starts.has(nxt)) continue;
        reach.add(nxt);
        queue.push(nxt);
      }
    }
    for (const e of graph.edges) {
      if (starts.has(e.target) && e.source.startsWith("src_ip:"))
        reach.add(e.source);
    }
    keep = reach;
  }
  const nodes = graph.nodes.filter(
    (n) => keep.has(n.id) && !hidden.has(n.kind),
  );
  const ids = new Set(nodes.map((n) => n.id));
  const edges = graph.edges.filter(
    (e) => ids.has(e.source) && ids.has(e.target),
  );
  return { ...graph, nodes, edges };
}
