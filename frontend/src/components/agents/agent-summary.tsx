"use client";

import type { AgentFingerprintRead, LureLayer } from "@/client/types.gen";
import {
  highestLayer,
  LAYER_COLOR,
  LAYER_META,
  LAYERS,
} from "@/components/agents/layer-pills";
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import { cn } from "@/lib/utils";

const DAY_MS = 24 * 60 * 60 * 1000;

export function compactNumber(n: number): string {
  return new Intl.NumberFormat("en", {
    notation: "compact",
    maximumFractionDigits: 1,
  }).format(n);
}

export function isActive(lastSeenIso: string): boolean {
  return Date.now() - new Date(lastSeenIso).getTime() < DAY_MS;
}

function Kpi({
  label,
  value,
  hint,
  color,
}: {
  label: string;
  value: string;
  hint?: string;
  color?: string;
}) {
  return (
    <div className="space-y-1 rounded-md border p-4">
      <p className="text-xs text-muted-foreground">{label}</p>
      <p
        className="text-2xl font-semibold tabular-nums"
        style={color ? { color } : undefined}
      >
        {value}
      </p>
      {hint ? <p className="text-xs text-muted-foreground">{hint}</p> : null}
    </div>
  );
}

/** Four headline numbers computed from the agents currently loaded. */
export function AgentKpis({
  agents,
  partial,
}: {
  agents: AgentFingerprintRead[];
  partial: boolean;
}) {
  const total = agents.length;
  const tarpitted = agents.filter(
    (a) => highestLayer(a.susceptibility, a.max_layer) >= 4,
  ).length;
  const tokens = agents.reduce((s, a) => s + a.tokens_burned_est, 0);
  const disclosed = agents.filter(
    (a) => a.claimed_model || a.claimed_provider,
  ).length;
  const active = agents.filter((a) => isActive(a.last_seen_at)).length;
  const suffix = partial ? "+" : "";

  return (
    <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
      <Kpi
        label="Agents fingerprinted"
        value={`${total}${suffix}`}
        hint={`${active} active in the last 24h`}
      />
      <Kpi
        label="Trapped in the tarpit (L4)"
        value={`${tarpitted}`}
        hint={
          total
            ? `${Math.round((tarpitted / total) * 100)}% of agents`
            : undefined
        }
        color={tarpitted > 0 ? LAYER_COLOR.L4 : undefined}
      />
      <Kpi
        label="Attacker tokens burned"
        value={`${compactNumber(tokens)}${suffix}`}
        hint="Estimated from tarpit bytes"
      />
      <Kpi
        label="Disclosed a model"
        value={`${disclosed}`}
        hint={total ? `${total - disclosed} stayed anonymous` : undefined}
      />
    </div>
  );
}

/**
 * How deep agents went: bar i = agents that obeyed layer i or deeper.
 * Clicking a bar filters the table to that depth.
 */
export function LayerFunnel({
  agents,
  selected,
  onSelect,
}: {
  agents: AgentFingerprintRead[];
  selected: LureLayer | null;
  onSelect: (layer: LureLayer | null) => void;
}) {
  const depth = agents.map((a) => highestLayer(a.susceptibility, a.max_layer));
  const counts = LAYERS.map((_, i) => depth.filter((d) => d >= i).length);
  const max = Math.max(1, ...counts);

  return (
    <div className="rounded-md border p-4">
      <div className="mb-3 flex items-baseline justify-between gap-2">
        <h3 className="text-sm font-medium">How deep agents went</h3>
        <p className="text-xs text-muted-foreground">
          Agents that obeyed each layer or deeper. Click to filter.
        </p>
      </div>
      <div className="grid grid-cols-5 gap-2">
        {LAYERS.map((l, i) => {
          const isSel = selected === l;
          const pct = (counts[i] / max) * 100;
          return (
            <Tooltip key={l}>
              <TooltipTrigger asChild>
                <button
                  type="button"
                  onClick={() => onSelect(isSel ? null : l)}
                  aria-pressed={isSel}
                  className={cn(
                    "group flex flex-col gap-1.5 rounded-md p-2 text-left transition-colors hover:bg-muted/60",
                    isSel && "bg-muted ring-1 ring-primary",
                  )}
                >
                  <div className="flex items-baseline justify-between">
                    <span className="font-mono text-[11px] text-muted-foreground">
                      {l}
                    </span>
                    <span className="text-sm font-semibold tabular-nums">
                      {counts[i]}
                    </span>
                  </div>
                  <div className="h-1.5 w-full overflow-hidden rounded-full bg-muted">
                    <div
                      className="h-full rounded-full transition-[width] duration-500"
                      style={{ width: `${pct}%`, background: LAYER_COLOR[l] }}
                    />
                  </div>
                  <span className="truncate text-[11px] text-muted-foreground">
                    {LAYER_META[l].name}
                  </span>
                </button>
              </TooltipTrigger>
              <TooltipContent>
                {LAYER_META[l].goal}. Signal: {LAYER_META[l].signal}
              </TooltipContent>
            </Tooltip>
          );
        })}
      </div>
    </div>
  );
}

/** Deterministic hue from a string, for the provider avatar. */
function hue(s: string): number {
  let h = 0;
  for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) % 360;
  return h;
}

/**
 * Small round badge with the provider's first letter. The text is attacker
 * supplied: it is only rendered as a text node, never as markup or a URL.
 */
export function ProviderAvatar({ provider }: { provider: string | null }) {
  if (!provider) {
    return (
      <span className="flex size-7 shrink-0 items-center justify-center rounded-full border border-dashed text-[11px] text-muted-foreground">
        ?
      </span>
    );
  }
  const h = hue(provider.toLowerCase());
  return (
    <span
      className="flex size-7 shrink-0 items-center justify-center rounded-full text-[11px] font-semibold uppercase"
      style={{
        background: `hsl(${h} 70% 55% / 0.16)`,
        color: `hsl(${h} 75% 68%)`,
      }}
    >
      {provider.trim().charAt(0)}
    </span>
  );
}

/** Token estimate with a thin bar relative to the biggest value on screen. */
export function TokenBar({ value, max }: { value: number; max: number }) {
  if (value <= 0) {
    return <span className="font-mono text-xs text-muted-foreground">0</span>;
  }
  const pct = Math.max(4, (value / Math.max(1, max)) * 100);
  return (
    <div className="w-28 space-y-1">
      <span className="font-mono text-xs tabular-nums">
        {compactNumber(value)}
      </span>
      <div className="h-1 w-full overflow-hidden rounded-full bg-muted">
        <div
          className="h-full rounded-full"
          style={{ width: `${pct}%`, background: LAYER_COLOR.L4 }}
        />
      </div>
    </div>
  );
}
