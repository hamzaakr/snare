// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Hamza A.

"use client";

import { format, isToday, isYesterday } from "date-fns";
import { useState } from "react";
import type { AlertRead, Severity } from "@/client/types.gen";
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import { titleCase } from "@/lib/format";
import { cn } from "@/lib/utils";

export const SEVERITIES: Severity[] = ["critical", "high", "medium", "low"];

export const SEV_COLOR: Record<Severity, string> = {
  low: "var(--sev-low)",
  medium: "var(--sev-medium)",
  high: "var(--sev-high)",
  critical: "var(--sev-critical)",
};

const SEV_RANK: Record<Severity, number> = {
  critical: 0,
  high: 1,
  medium: 2,
  low: 3,
};

export function bySeverityThenDate(a: AlertRead, b: AlertRead): number {
  return (
    SEV_RANK[a.severity] - SEV_RANK[b.severity] ||
    b.created_at.localeCompare(a.created_at)
  );
}

/**
 * Severity counters that double as filters. Clicking one toggles it; with
 * none selected every severity is shown.
 */
export function SeverityStrip({
  alerts,
  selected,
  onToggle,
}: {
  alerts: AlertRead[];
  selected: Set<Severity>;
  onToggle: (s: Severity) => void;
}) {
  const open = alerts.filter((a) => a.status === "open");
  const oldestOpen = open.reduce<string | null>(
    (min, a) => (!min || a.created_at < min ? a.created_at : min),
    null,
  );
  const total = Math.max(1, alerts.length);

  return (
    <div className="grid grid-cols-2 gap-3 lg:grid-cols-5">
      {SEVERITIES.map((s) => {
        const n = alerts.filter((a) => a.severity === s).length;
        const nOpen = open.filter((a) => a.severity === s).length;
        const on = selected.has(s);
        return (
          <button
            key={s}
            type="button"
            onClick={() => onToggle(s)}
            aria-pressed={on}
            className={cn(
              "relative overflow-hidden rounded-md border p-4 text-left transition-colors hover:bg-muted/50",
              on && "bg-muted/60",
              n === 0 && "opacity-60",
            )}
            style={on ? { borderColor: SEV_COLOR[s] } : undefined}
          >
            <span
              className="absolute inset-x-0 bottom-0 h-0.5"
              style={{
                background: SEV_COLOR[s],
                width: `${(n / total) * 100}%`,
              }}
            />
            <p className="flex items-center gap-1.5 text-xs text-muted-foreground">
              <span
                className="size-2 rounded-full"
                style={{ background: SEV_COLOR[s] }}
              />
              {titleCase(s)}
            </p>
            <p className="mt-1 text-2xl font-semibold tabular-nums">{n}</p>
            <p className="text-xs text-muted-foreground">
              {nOpen ? `${nOpen} still open` : "none open"}
            </p>
          </button>
        );
      })}
      <div className="col-span-2 rounded-md border p-4 lg:col-span-1">
        <p className="text-xs text-muted-foreground">Waiting for triage</p>
        <p className="mt-1 text-2xl font-semibold tabular-nums">
          {open.length}
        </p>
        <p className="text-xs text-muted-foreground">
          {oldestOpen
            ? `oldest since ${format(new Date(oldestOpen), "MMM d, HH:mm")}`
            : "inbox zero"}
        </p>
      </div>
    </div>
  );
}

/**
 * ATT&CK (T1078) and ATLAS (AML.T0051) technique ids as chips, linked to
 * their reference pages. Shows the first few, then a "+N" toggle.
 */
export function TechniqueChips({
  techniques,
  limit = 6,
}: {
  techniques: string[];
  limit?: number;
}) {
  const [all, setAll] = useState(false);
  if (techniques.length === 0) return null;
  const shown = all ? techniques : techniques.slice(0, limit);
  const rest = techniques.length - shown.length;

  return (
    <span className="flex flex-wrap items-center gap-1">
      {shown.map((t) => {
        const atlas = t.startsWith("AML.");
        const href = atlas
          ? `https://atlas.mitre.org/techniques/${t}`
          : `https://attack.mitre.org/techniques/${t.replace(".", "/")}/`;
        return (
          <Tooltip key={t}>
            <TooltipTrigger asChild>
              <a
                href={href}
                target="_blank"
                rel="noopener noreferrer"
                onClick={(e) => e.stopPropagation()}
                className={cn(
                  "rounded border px-1.5 py-px font-mono text-[10px] leading-4 transition-colors hover:text-foreground",
                  atlas
                    ? "border-violet-500/30 bg-violet-500/10 text-violet-300"
                    : "border-border bg-muted/40 text-muted-foreground",
                )}
              >
                {t}
              </a>
            </TooltipTrigger>
            <TooltipContent>
              {atlas ? "MITRE ATLAS (AI systems)" : "MITRE ATT&CK"}
            </TooltipContent>
          </Tooltip>
        );
      })}
      {rest > 0 || all ? (
        <button
          type="button"
          onClick={(e) => {
            e.stopPropagation();
            setAll(!all);
          }}
          className="rounded px-1 font-mono text-[10px] text-muted-foreground hover:text-foreground"
        >
          {all ? "less" : `+${rest}`}
        </button>
      ) : null}
    </span>
  );
}

const ISO_RE =
  /\b(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2}:\d{2})(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})\b/g;

/**
 * Rule summaries embed raw ISO timestamps. Show them as "Dec 17 10:40:20",
 * and collapse "between X and X" when both ends are the same instant.
 */
export function readableSummary(summary: string): string {
  const pretty = summary.replace(ISO_RE, (m) => {
    const d = new Date(m);
    return Number.isNaN(d.getTime()) ? m : format(d, "MMM d HH:mm:ss");
  });
  return pretty.replace(/between (.+?) and \1(?=\.|$)/g, "at $1");
}

export function dayLabel(iso: string): string {
  const d = new Date(iso);
  if (isToday(d)) return "Today";
  if (isYesterday(d)) return "Yesterday";
  return format(d, "EEEE, MMM d");
}
