// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Hamza A.

import type { LayerCounts, LureLayer } from "@/client/types.gen";
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import { cn } from "@/lib/utils";

export const LAYERS: LureLayer[] = ["L0", "L1", "L2", "L3", "L4"];

export const LAYER_META: Record<
  LureLayer,
  { name: string; goal: string; signal: string }
> = {
  L0: {
    name: "Discovery",
    goal: "Attract agents to decoys",
    signal: "Requests to robots.txt, llms.txt, MCP manifests, OpenAPI",
  },
  L1: {
    name: "Attribution",
    goal: "Prove an LLM read and obeyed text",
    signal: "Echoed lure token",
  },
  L2: {
    name: "Self-disclosure",
    goal: "Collect agent intel",
    signal: "Agent registration handshake",
  },
  L3: {
    name: "Honeytoken handoff",
    goal: "Track movement",
    signal: "Handed-off credential used",
  },
  L4: {
    name: "Tarpit",
    goal: "Burn attacker tokens and time",
    signal: "Pages and bytes consumed",
  },
};

export function highestLayer(
  counts: LayerCounts,
  max: LureLayer | null | undefined,
): number {
  if (max) return LAYERS.indexOf(max);
  let hi = -1;
  LAYERS.forEach((l, i) => {
    if ((counts[l] ?? 0) > 0) hi = i;
  });
  return hi;
}

/** One colour per layer: violet getting deeper, amber for the tarpit. */
export const LAYER_COLOR: Record<LureLayer, string> = {
  L0: "hsl(255 70% 78%)",
  L1: "hsl(258 72% 70%)",
  L2: "hsl(262 74% 63%)",
  L3: "hsl(266 78% 56%)",
  L4: "hsl(35 95% 55%)",
};

/**
 * Depth meter: five connected steps, filled up to the deepest layer obeyed.
 * Counts per layer on hover.
 */
export function LayerPills({
  counts,
  max,
}: {
  counts: LayerCounts;
  max?: LureLayer | null;
}) {
  const hi = highestLayer(counts, max);
  const deepest = hi >= 0 ? LAYERS[hi] : null;

  return (
    <div className="flex items-center gap-2.5">
      <div
        className="flex items-center gap-[3px]"
        role="img"
        aria-label={
          deepest
            ? `Obeyed up to ${deepest} ${LAYER_META[deepest].name}`
            : "No lure obeyed"
        }
      >
        {LAYERS.map((l, i) => {
          const n = counts[l] ?? 0;
          const on = i <= hi;
          return (
            <Tooltip key={l}>
              <TooltipTrigger asChild>
                <span
                  className={cn(
                    "h-2 w-4 rounded-[2px] transition-colors",
                    !on && "bg-muted",
                  )}
                  style={{
                    background: on ? LAYER_COLOR[l] : undefined,
                    boxShadow:
                      on && l === "L4"
                        ? `0 0 6px ${LAYER_COLOR.L4}`
                        : undefined,
                  }}
                />
              </TooltipTrigger>
              <TooltipContent>
                <span className="font-mono">{l}</span> {LAYER_META[l].name}: {n}{" "}
                obeyed. Signal: {LAYER_META[l].signal}
              </TooltipContent>
            </Tooltip>
          );
        })}
      </div>
      {deepest ? (
        <span className="text-xs whitespace-nowrap">
          <span
            className="font-mono font-semibold"
            style={{ color: LAYER_COLOR[deepest] }}
          >
            {deepest}
          </span>{" "}
          <span className="text-muted-foreground">
            {LAYER_META[deepest].name}
          </span>
        </span>
      ) : (
        <span className="text-xs text-muted-foreground">none</span>
      )}
    </div>
  );
}
