// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Hamza A.

"use client";

import { NetworkIcon, PlayIcon, SquareIcon } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import type { GraphNodeKind } from "@/client/types.gen";
import { EmptyState } from "@/components/common/empty-state";
import { ErrorState } from "@/components/common/error-state";
import { PageBody, PageHeader } from "@/components/common/page-header";
import {
  filterGraph,
  GraphCanvas,
  GraphLegend,
  rankActors,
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

const TOP = "top";
const ALL = "all";
/** The graph opens on this many attackers so it stays readable. */
const TOP_N = 10;

export default function GraphPage() {
  const workspaceId = useWorkspaceId();
  const [range, setRange] = useState("24h");
  // Until the user picks a range, an empty one widens to the next (24h, 7d, all).
  const [userPicked, setPicked] = useState(false);
  const [widenedFrom, setWidenedFrom] = useState<string | null>(null);
  const since = useMemo(() => {
    const s = RANGES[range];
    return s === null ? null : new Date(Date.now() - s * 1000).toISOString();
  }, [range]);
  const graphQuery = useWorkspaceGraph(workspaceId, since);
  const { data, isLoading } = graphQuery;
  useEffect(() => {
    if (userPicked || isLoading || !data || data.nodes.length > 0) return;
    const keys = Object.keys(RANGES);
    const next = keys[keys.indexOf(range) + 1];
    if (!next) return;
    setWidenedFrom((w) => w ?? range);
    setRange(next);
  }, [userPicked, isLoading, data, range]);
  const [hidden, setHidden] = useState<Set<GraphNodeKind>>(new Set());
  // "top" = the most dangerous attackers, "all" = everyone, else one actor id.
  const [scope, setScope] = useState<string>(TOP);
  const [replaying, setReplaying] = useState(false);
  const actors = useMemo(() => (data ? rankActors(data) : []), [data]);
  const scopeValue =
    scope === TOP || scope === ALL || actors.some((a) => a.id === scope)
      ? scope
      : TOP;
  const picked = useMemo(() => {
    if (scopeValue === ALL) return null;
    if (scopeValue === TOP)
      return actors.length > TOP_N
        ? actors.slice(0, TOP_N).map((a) => a.id)
        : null;
    return [scopeValue];
  }, [scopeValue, actors]);
  const shown = useMemo(
    () => (data ? filterGraph(data, hidden, picked) : null),
    [data, hidden, picked],
  );
  const toggle = (k: GraphNodeKind) =>
    setHidden((prev) => {
      const next = new Set(prev);
      if (next.has(k)) next.delete(k);
      else next.add(k);
      return next;
    });
  const filtered = hidden.size > 0 || scopeValue !== TOP;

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
            onValueChange={(v) => {
              if (!v) return;
              setPicked(true);
              setWidenedFrom(null);
              setRange(v);
            }}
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
          {widenedFrom ? (
            <p className="text-xs text-muted-foreground">
              Nothing in the last {widenedFrom}, showing{" "}
              {range === "all" ? "all time" : `the last ${range}`}.
            </p>
          ) : null}
          <div className="flex flex-wrap items-center gap-3">
            <Select value={scopeValue} onValueChange={setScope}>
              <SelectTrigger size="sm" className="w-64">
                <SelectValue placeholder={`Top ${TOP_N} attackers`} />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value={TOP}>
                  Top {Math.min(TOP_N, actors.length)} attackers
                </SelectItem>
                <SelectItem value={ALL}>
                  All attackers ({actors.length})
                </SelectItem>
                {actors.map((a) => {
                  const score = a.properties?.malicious;
                  return (
                    <SelectItem key={a.id} value={a.id}>
                      {a.label}
                      {typeof score === "number" ? ` · ${score}` : ""}
                    </SelectItem>
                  );
                })}
              </SelectContent>
            </Select>
            <GraphLegend hidden={hidden} onToggle={toggle} />
            {filtered && (
              <Button
                variant="ghost"
                size="sm"
                onClick={() => {
                  setHidden(new Set());
                  setScope(TOP);
                }}
              >
                Reset
              </Button>
            )}
            <span className="ml-auto text-xs text-muted-foreground">
              {shown?.nodes.length ?? 0} / {data.nodes.length} nodes
            </span>
            <Button
              variant="outline"
              size="sm"
              disabled={!shown || shown.edges.length === 0}
              onClick={() => setReplaying((r) => !r)}
            >
              {replaying ? <SquareIcon /> : <PlayIcon />}
              {replaying ? "Stop" : "Replay attack"}
            </Button>
          </div>
          {shown && shown.nodes.length > 0 ? (
            <GraphCanvas
              key={`${range}|${scopeValue}|${[...hidden].sort().join(",")}`}
              graph={shown}
              height="calc(100vh - 18rem)"
              replaying={replaying}
              onReplayEnd={() => setReplaying(false)}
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
