"use client";

import dagre from "@dagrejs/dagre";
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
  useNodesState,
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
import { useEffect, useMemo } from "react";
import type { GraphNodeKind, GraphPayload } from "@/client/types.gen";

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
      style={{ borderLeft: `3px solid ${meta.color}` }}
    >
      <Handle
        type="target"
        position={Position.Left}
        className="!opacity-0"
        isConnectable={false}
      />
      <Icon className="size-3.5 shrink-0" style={{ color: meta.color }} />
      <span className="max-w-44 truncate">{data.label}</span>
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
const W = 190;
const H = 36;

function layout(graph: GraphPayload): {
  nodes: Node<NodeData>[];
  edges: Edge[];
} {
  const g = new dagre.graphlib.Graph();
  g.setGraph({ rankdir: "LR", nodesep: 24, ranksep: 70 });
  g.setDefaultEdgeLabel(() => ({}));
  for (const n of graph.nodes) g.setNode(n.id, { width: W, height: H });
  for (const e of graph.edges) g.setEdge(e.source, e.target);
  dagre.layout(g);
  const nodes = graph.nodes.map((n): Node<NodeData> => {
    const p = g.node(n.id);
    return {
      id: n.id,
      type: "decoy",
      position: { x: p.x - W / 2, y: p.y - H / 2 },
      data: { label: n.label, kind: n.kind },
    };
  });
  const edges = graph.edges.map(
    (e): Edge => ({
      id: e.id,
      source: e.source,
      target: e.target,
      label:
        (e.weight ?? 1) > 1
          ? `${e.kind.replace(/_/g, " ")} x${e.weight}`
          : e.kind.replace(/_/g, " "),
      labelStyle: { fontSize: 10, fill: "var(--muted-foreground)" },
      labelBgStyle: { fill: "var(--background)" },
      markerEnd: { type: MarkerType.ArrowClosed },
      style: { stroke: "var(--muted-foreground)", strokeWidth: 1 },
    }),
  );
  return { nodes, edges };
}

export function GraphCanvas({
  graph,
  height = "32rem",
}: {
  graph: GraphPayload;
  height?: string;
}) {
  const laid = useMemo(() => layout(graph), [graph]);
  const [nodes, setNodes, onNodesChange] = useNodesState(laid.nodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState(laid.edges);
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
    <div className="w-full rounded-md border" style={{ height }}>
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        nodeTypes={nodeTypes}
        fitView
        minZoom={0.2}
        nodesConnectable={false}
        proOptions={{ hideAttribution: true }}
      >
        <Background gap={20} />
        <Controls showInteractive={false} />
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

/** Keep only the kinds not hidden and, if an actor is picked, what it reaches. */
export function filterGraph(
  graph: GraphPayload,
  hidden: Set<GraphNodeKind>,
  actor: string | null,
): GraphPayload {
  let keep = new Set(graph.nodes.map((n) => n.id));
  if (actor) {
    // Follow arrows forward from the actor, and back to the IPs it used.
    const out = new Map<string, string[]>();
    for (const e of graph.edges) {
      if (!out.has(e.source)) out.set(e.source, []);
      out.get(e.source)?.push(e.target);
    }
    const reach = new Set([actor]);
    const queue = [actor];
    while (queue.length) {
      const cur = queue.shift() as string;
      for (const nxt of out.get(cur) ?? []) {
        if (!reach.has(nxt) && !nxt.startsWith("actor:")) {
          reach.add(nxt);
          queue.push(nxt);
        }
      }
    }
    for (const e of graph.edges) {
      if (e.target === actor && e.source.startsWith("src_ip:"))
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
