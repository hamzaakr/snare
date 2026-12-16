"use client";

import { NetworkIcon } from "lucide-react";
import { useMemo, useState } from "react";
import type { GraphNodeKind } from "@/client/types.gen";
import { EmptyState } from "@/components/common/empty-state";
import { ErrorState } from "@/components/common/error-state";
import { PageBody, PageHeader } from "@/components/common/page-header";
import {
  filterGraph,
  GraphCanvas,
  GraphLegend,
} from "@/components/graph/graph-canvas";
import { Button } from "@/components/ui/button";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";
import { useWorkspaceGraph } from "@/hooks/use-graph";
import { useWorkspaceId } from "@/hooks/use-workspace-id";

const RANGES: Record<string, number | null> = {
  "1h": 3600,
  "24h": 86400,
  "7d": 604800,
  all: null,
};

export default function GraphPage() {
  const workspaceId = useWorkspaceId();
  const [range, setRange] = useState("24h");
  const since = useMemo(() => {
    const s = RANGES[range];
    return s === null ? null : new Date(Date.now() - s * 1000).toISOString();
  }, [range]);
  const graphQuery = useWorkspaceGraph(workspaceId, since);
  const { data, isLoading } = graphQuery;
  const [hidden, setHidden] = useState<Set<GraphNodeKind>>(new Set());
  const [actor, setActor] = useState<string | null>(null);
  const actors = useMemo(
    () =>
      (data?.nodes ?? [])
        .filter((n) => n.kind === "actor")
        .sort((a, b) => a.label.localeCompare(b.label)),
    [data],
  );
  const actorId = actor && actors.some((a) => a.id === actor) ? actor : null;
  const shown = useMemo(
    () => (data ? filterGraph(data, hidden, actorId) : null),
    [data, hidden, actorId],
  );
  const toggle = (k: GraphNodeKind) =>
    setHidden((prev) => {
      const next = new Set(prev);
      if (next.has(k)) next.delete(k);
      else next.add(k);
      return next;
    });
  const filtered = hidden.size > 0 || actorId !== null;

  return (
    <PageBody wide>
      <PageHeader
        title="Attack graph"
        description="Actors, source IPs, decoys, credentials and techniques across the workspace."
        actions={
          <ToggleGroup
            type="single"
            variant="outline"
            size="sm"
            value={range}
            onValueChange={(v) => v && setRange(v)}
          >
            {Object.keys(RANGES).map((r) => (
              <ToggleGroupItem key={r} value={r}>
                {r}
              </ToggleGroupItem>
            ))}
          </ToggleGroup>
        }
      />
      {graphQuery.isError ? (
        <ErrorState
          error={graphQuery.error}
          onRetry={() => graphQuery.refetch()}
        />
      ) : isLoading ? (
        <Skeleton className="h-[36rem] w-full" />
      ) : !data || data.nodes.length === 0 ? (
        <EmptyState
          icon={NetworkIcon}
          title="No graph data in this range"
          description="The graph builds as sessions touch your decoys. Try a wider time range."
        />
      ) : (
        <>
          <div className="flex flex-wrap items-center gap-3">
            <Select
              value={actorId ?? "all"}
              onValueChange={(v) => setActor(v === "all" ? null : v)}
            >
              <SelectTrigger size="sm" className="w-56">
                <SelectValue placeholder="All attackers" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">
                  All attackers ({actors.length})
                </SelectItem>
                {actors.map((a) => (
                  <SelectItem key={a.id} value={a.id}>
                    {a.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            <GraphLegend hidden={hidden} onToggle={toggle} />
            {filtered && (
              <Button
                variant="ghost"
                size="sm"
                onClick={() => {
                  setHidden(new Set());
                  setActor(null);
                }}
              >
                Reset
              </Button>
            )}
            <span className="ml-auto text-xs text-muted-foreground">
              {shown?.nodes.length ?? 0} / {data.nodes.length} nodes
            </span>
          </div>
          {shown && shown.nodes.length > 0 ? (
            <GraphCanvas
              key={`${range}|${actorId}|${[...hidden].sort().join(",")}`}
              graph={shown}
              height="calc(100vh - 18rem)"
            />
          ) : (
            <EmptyState
              icon={NetworkIcon}
              title="Nothing matches these filters"
              description="Show more node types or pick another attacker."
            />
          )}
        </>
      )}
    </PageBody>
  );
}
