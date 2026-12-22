// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Hamza A.

"use client";

import {
  BellIcon,
  CheckIcon,
  EyeIcon,
  RotateCcwIcon,
  SearchIcon,
  XIcon,
} from "lucide-react";
import Link from "next/link";
import { Fragment, useEffect, useMemo, useState } from "react";
import { toast } from "sonner";
import type { AlertRead, AlertStatus, Severity } from "@/client/types.gen";
import {
  bySeverityThenDate,
  dayLabel,
  readableSummary,
  SEV_COLOR,
  SeverityStrip,
  TechniqueChips,
} from "@/components/alerts/alert-summary";
import {
  AlertStatusBadge,
  SeverityBadge,
} from "@/components/alerts/severity-badge";
import { EmptyState } from "@/components/common/empty-state";
import { ErrorState } from "@/components/common/error-state";
import { PageBody, PageHeader } from "@/components/common/page-header";
import { Pagination } from "@/components/common/pagination";
import { RelativeTime } from "@/components/common/relative-time";
import { TableSkeleton } from "@/components/common/table-skeleton";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import { useAlertSummary, useAlerts, useUpdateAlert } from "@/hooks/use-alerts";
import { useKnownActorNames } from "@/hooks/use-known-actors";
import { useWorkspaceId } from "@/hooks/use-workspace-id";
import { apiErrorMessage } from "@/lib/api";
import { cn } from "@/lib/utils";

const FILTERS: { value: string; label: string; status?: AlertStatus[] }[] = [
  { value: "active", label: "Active", status: ["open", "acknowledged"] },
  { value: "open", label: "Open", status: ["open"] },
  {
    value: "resolved",
    label: "Resolved",
    status: ["resolved", "false_positive"],
  },
  { value: "suppressed", label: "Suppressed", status: ["suppressed"] },
  { value: "all", label: "All" },
];

export default function AlertsPage() {
  const workspaceId = useWorkspaceId();
  const [filter, setFilter] = useState("active");
  const status = FILTERS.find((f) => f.value === filter)?.status;
  const alerts = useAlerts(workspaceId, status);
  const summary = useAlertSummary(workspaceId, status);
  const [sevFilter, setSevFilter] = useState<Set<Severity>>(new Set());
  const [query, setQuery] = useState("");
  const [sort, setSort] = useState<"newest" | "severity">("newest");
  const data = useMemo(() => {
    const q = query.trim().toLowerCase();
    const rows = alerts.items.filter(
      (a) =>
        (sevFilter.size === 0 || sevFilter.has(a.severity)) &&
        (!q ||
          a.title.toLowerCase().includes(q) ||
          a.summary.toLowerCase().includes(q) ||
          a.rule_key.toLowerCase().includes(q) ||
          a.techniques.some((t) => t.toLowerCase().includes(q))),
    );
    return sort === "severity"
      ? [...rows].sort(bySeverityThenDate)
      : [...rows].sort((a, b) => b.created_at.localeCompare(a.created_at));
  }, [alerts.items, sevFilter, query, sort]);
  const filtered = sevFilter.size > 0 || query.trim() !== "";

  const [pageSize, setPageSize] = useState(25);
  const [page, setPage] = useState(0);
  const pageCount = Math.max(1, Math.ceil(data.length / pageSize));
  const pageRows = data.slice(page * pageSize, (page + 1) * pageSize);
  // Back to page 1 whenever what is listed changes.
  useEffect(() => setPage(0), [filter, sevFilter, query, sort, pageSize]);
  // Never sit past the last page (e.g. after resolving the last rows).
  useEffect(() => {
    if (page > pageCount - 1 && !alerts.isFetchingNextPage) {
      setPage(pageCount - 1);
    }
  }, [page, pageCount, alerts.isFetchingNextPage]);

  function toggleSeverity(s: Severity) {
    setSevFilter((prev) => {
      const next = new Set(prev);
      if (next.has(s)) next.delete(s);
      else next.add(s);
      return next;
    });
  }
  const update = useUpdateAlert(workspaceId);
  const actorNames = useKnownActorNames(workspaceId);
  const base = `/workspaces/${workspaceId}`;

  function setStatus(alertId: string, next: AlertStatus) {
    update.mutate(
      { alertId, status: next },
      {
        onSuccess: () => {
          if (next === "resolved") toast.success("Alert resolved");
        },
        onError: (e) => toast.error(apiErrorMessage(e)),
      },
    );
  }

  return (
    <PageBody wide>
      <PageHeader
        title="Alerts"
        description="Triage what your decoys caught."
      />
      <Tabs value={filter} onValueChange={setFilter}>
        <TabsList variant="line">
          {FILTERS.map((f) => (
            <TabsTrigger key={f.value} value={f.value}>
              {f.label}
            </TabsTrigger>
          ))}
        </TabsList>
      </Tabs>
      {!alerts.isLoading && alerts.items.length > 0 && summary.data ? (
        <SeverityStrip
          summary={summary.data}
          selected={sevFilter}
          onToggle={toggleSeverity}
        />
      ) : null}
      {!alerts.isLoading && alerts.items.length > 0 ? (
        <div className="flex flex-wrap items-center gap-2">
          <div className="relative w-full sm:w-80">
            <SearchIcon className="pointer-events-none absolute top-1/2 left-2.5 size-3.5 -translate-y-1/2 text-muted-foreground" />
            <Input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search title, summary, rule, technique"
              className="pl-8"
              aria-label="Search alerts"
            />
          </div>
          <ToggleGroup
            type="single"
            variant="outline"
            size="sm"
            value={sort}
            onValueChange={(v) => v && setSort(v as "newest" | "severity")}
          >
            <ToggleGroupItem
              value="newest"
              className="data-[state=on]:bg-primary data-[state=on]:text-primary-foreground"
            >
              Newest
            </ToggleGroupItem>
            <ToggleGroupItem
              value="severity"
              className="data-[state=on]:bg-primary data-[state=on]:text-primary-foreground"
            >
              Severity
            </ToggleGroupItem>
          </ToggleGroup>
          {filtered ? (
            <>
              <span className="text-xs text-muted-foreground">
                {data.length} of {alerts.items.length} shown
              </span>
              <Button
                size="sm"
                variant="ghost"
                onClick={() => {
                  setSevFilter(new Set());
                  setQuery("");
                }}
              >
                Clear filters
              </Button>
            </>
          ) : null}
        </div>
      ) : null}
      {alerts.isError ? (
        <ErrorState error={alerts.error} onRetry={() => alerts.refetch()} />
      ) : null}
      {alerts.isLoading ? <TableSkeleton /> : null}
      {!alerts.isLoading && !alerts.isError && alerts.items.length === 0 ? (
        <EmptyState
          icon={BellIcon}
          title="No alerts here"
          description="Alerts appear when a rule matches or a session crosses a score threshold."
          action={
            <Button asChild variant="outline" size="sm">
              <Link href={`${base}/decoys`}>Review decoys</Link>
            </Button>
          }
        />
      ) : null}
      {alerts.items.length > 0 && data.length === 0 ? (
        <p className="rounded-md border border-dashed p-6 text-center text-sm text-muted-foreground">
          No alert matches these filters.
        </p>
      ) : null}
      {data.length > 0 ? (
        <ul className="overflow-hidden rounded-md border">
          {pageRows.map((a, i) => {
            const prev = pageRows[i - 1];
            const day = dayLabel(a.created_at);
            const showDay =
              sort === "newest" && (!prev || dayLabel(prev.created_at) !== day);
            return (
              <Fragment key={a.id}>
                {showDay ? (
                  <li className="border-b bg-muted/30 px-4 py-1.5 text-[11px] font-medium tracking-wide text-muted-foreground uppercase">
                    {day}
                  </li>
                ) : null}
                <AlertRow
                  alert={a}
                  base={base}
                  actorName={
                    a.known_actor_id
                      ? (actorNames.get(a.known_actor_id) ?? "deleted")
                      : null
                  }
                  onStatus={(next) => setStatus(a.id, next)}
                />
              </Fragment>
            );
          })}
        </ul>
      ) : null}
      {!alerts.isLoading && alerts.items.length > 0 ? (
        <Pagination
          page={page}
          pageSize={pageSize}
          total={data.length}
          hasMore={Boolean(alerts.hasNextPage)}
          loading={alerts.isFetchingNextPage}
          onPage={(p) => {
            setPage(p);
            window.scrollTo({ top: 0, behavior: "smooth" });
          }}
          onPageSize={setPageSize}
          onLoadMore={() =>
            alerts.fetchNextPage().then(() => setPage((p) => p + 1))
          }
        />
      ) : null}
    </PageBody>
  );
}

function AlertRow({
  alert: a,
  base,
  actorName,
  onStatus,
}: {
  alert: AlertRead;
  base: string;
  actorName: string | null;
  onStatus: (next: AlertStatus) => void;
}) {
  const [expanded, setExpanded] = useState(false);
  // Show the new status at once; the list refetch then moves the row.
  const [pending, setPending] = useState<AlertStatus | null>(null);
  const status = pending ?? a.status;
  const resolved = status === "resolved";
  const change = (next: AlertStatus) => {
    setPending(next);
    onStatus(next);
  };
  const summary = readableSummary(a.summary);
  return (
    <li
      className={cn(
        "group relative flex items-start gap-4 border-b py-3 pr-4 pl-5 last:border-b-0 hover:bg-muted/20",
        status === "false_positive" && "opacity-70",
        resolved && "bg-emerald-500/[0.06] hover:bg-emerald-500/10",
      )}
    >
      <span
        className="absolute inset-y-0 left-0 w-[3px]"
        style={{
          background: resolved ? "rgb(16 185 129)" : SEV_COLOR[a.severity],
        }}
      />
      <div className="w-20 shrink-0 pt-0.5">
        <SeverityBadge value={a.severity} />
      </div>
      <div className="min-w-0 flex-1 space-y-1.5">
        <div className="flex flex-wrap items-center gap-2">
          <p className="text-sm font-medium">{a.title}</p>
          <AlertStatusBadge value={status} />
        </div>
        <button
          type="button"
          onClick={() => setExpanded(!expanded)}
          className={cn(
            "block text-left text-sm text-muted-foreground",
            !expanded && "line-clamp-2",
          )}
          title={expanded ? undefined : "Show the full summary"}
        >
          {summary}
        </button>
        <div className="flex flex-wrap items-center gap-x-3 gap-y-1.5 text-xs">
          <RelativeTime value={a.created_at} />
          <TechniqueChips techniques={a.techniques} />
          <PolicyBadge alert={a} base={base} actorName={actorName} />
          {a.session_id ? (
            <Link
              href={`${base}/sessions/${a.session_id}`}
              className="text-primary hover:underline"
            >
              View session
            </Link>
          ) : null}
        </div>
      </div>
      <AlertActions status={status} onStatus={change} />
    </li>
  );
}

/** Why the severity changed: a known actor, an internal AI agent or a workspace policy. */
function PolicyBadge({
  alert: a,
  base,
  actorName,
}: {
  alert: AlertRead;
  base: string;
  actorName: string | null;
}) {
  const was = a.original_severity ? `, was ${a.original_severity}` : "";
  const chip =
    "rounded-sm border border-border/60 bg-muted/60 px-1.5 py-px text-[11px] text-muted-foreground";
  if (a.known_actor_id) {
    const internal = a.policy === "internal_agent";
    return (
      <Link
        href={internal ? `${base}/ai-findings` : `${base}/known-actors`}
        className={cn(chip, "hover:text-foreground hover:underline")}
      >
        {internal ? "Internal agent (AI finding)" : "Known actor"}: {actorName}
        {a.policy && !internal ? ` (${a.policy})` : ""}
        {was}
      </Link>
    );
  }
  if (a.policy) {
    return (
      <span className={chip}>
        Workspace policy: {a.policy}
        {was}
      </span>
    );
  }
  return null;
}

/**
 * Triage actions as one segmented control. Resolve is the main action and
 * keeps its label; acknowledge and false positive are icons with tooltips.
 * Dimmed until the row is hovered or focused, so long lists stay calm.
 */
function AlertActions({
  status,
  onStatus,
}: {
  status: AlertStatus;
  onStatus: (next: AlertStatus) => void;
}) {
  const done = status === "resolved" || status === "false_positive";
  const seg =
    "inline-flex h-8 items-center gap-1.5 px-2.5 text-xs font-medium text-muted-foreground transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring";

  if (status === "resolved") {
    return (
      <div className="flex shrink-0 items-center overflow-hidden rounded-md border border-emerald-500/40 bg-emerald-500/10">
        <span className={cn(seg, "text-emerald-400")}>
          <CheckIcon className="size-3.5" /> Resolved
        </span>
        <Tooltip>
          <TooltipTrigger asChild>
            <button
              type="button"
              aria-label="Reopen"
              onClick={() => onStatus("open")}
              className={cn(
                seg,
                "border-l border-emerald-500/40 text-emerald-400/70 hover:bg-muted hover:text-foreground",
              )}
            >
              <RotateCcwIcon className="size-3.5" />
            </button>
          </TooltipTrigger>
          <TooltipContent>Reopen</TooltipContent>
        </Tooltip>
      </div>
    );
  }

  if (done) {
    return (
      <button
        type="button"
        onClick={() => onStatus("open")}
        className={cn(
          seg,
          "shrink-0 rounded-md border opacity-70 group-hover:opacity-100 hover:bg-muted hover:text-foreground",
        )}
      >
        <RotateCcwIcon className="size-3.5" /> Reopen
      </button>
    );
  }

  return (
    <div className="flex shrink-0 items-center overflow-hidden rounded-md border bg-background/40 opacity-80 transition-opacity group-focus-within:opacity-100 group-hover:opacity-100">
      {status === "open" ? (
        <Tooltip>
          <TooltipTrigger asChild>
            <button
              type="button"
              aria-label="Acknowledge"
              onClick={() => onStatus("acknowledged")}
              className={cn(seg, "hover:bg-sky-500/15 hover:text-sky-300")}
            >
              <EyeIcon className="size-3.5" />
            </button>
          </TooltipTrigger>
          <TooltipContent>Acknowledge: you are looking at it</TooltipContent>
        </Tooltip>
      ) : null}
      <button
        type="button"
        onClick={() => onStatus("resolved")}
        className={cn(
          seg,
          status === "open" && "border-l",
          "text-foreground hover:bg-emerald-500/15 hover:text-emerald-300",
        )}
      >
        <CheckIcon className="size-3.5" /> Resolve
      </button>
      <Tooltip>
        <TooltipTrigger asChild>
          <button
            type="button"
            aria-label="Mark as false positive"
            onClick={() => onStatus("false_positive")}
            className={cn(
              seg,
              "border-l hover:bg-rose-500/15 hover:text-rose-300",
            )}
          >
            <XIcon className="size-3.5" />
          </button>
        </TooltipTrigger>
        <TooltipContent>False positive</TooltipContent>
      </Tooltip>
    </div>
  );
}
