// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Hamza A.

"use client";

import { format } from "date-fns";
import { Area, AreaChart, CartesianGrid, XAxis, YAxis } from "recharts";
import type { ClassificationTimeseriesPoint } from "@/client/types.gen";
import {
  type ChartConfig,
  ChartContainer,
  ChartLegend,
  ChartLegendContent,
  ChartTooltip,
  ChartTooltipContent,
} from "@/components/ui/chart";

const config = {
  human: { label: "Human", color: "var(--cls-human)" },
  script: { label: "Script", color: "var(--cls-script)" },
  ai_agent: { label: "AI agent", color: "var(--cls-agent)" },
  unknown: { label: "Unknown", color: "var(--cls-unknown)" },
} satisfies ChartConfig;

const KEYS = ["unknown", "human", "script", "ai_agent"] as const;

const DAY_MS = 86_400_000;

/**
 * The API buckets by hour for 24h and by day for 7d/30d. Daily buckets all
 * start at midnight, so they are labelled with the date, not the time.
 */
export function bucketPattern(
  data: Pick<ClassificationTimeseriesPoint, "bucket">[],
): string {
  if (data.length < 2) return "HH:mm";
  const step =
    new Date(data[1].bucket).getTime() - new Date(data[0].bucket).getTime();
  return step >= DAY_MS ? "MMM d" : "HH:mm";
}

export function EventsChart({
  data,
}: {
  data: ClassificationTimeseriesPoint[];
}) {
  const pattern = bucketPattern(data);
  const rows = data.map((p) => ({
    ...p,
    bucket: format(new Date(p.bucket), pattern),
  }));
  return (
    <ChartContainer config={config} className="h-56 w-full">
      <AreaChart data={rows} margin={{ left: 0, right: 8, top: 8 }}>
        <CartesianGrid vertical={false} />
        <XAxis
          dataKey="bucket"
          tickLine={false}
          axisLine={false}
          minTickGap={32}
        />
        <YAxis
          tickLine={false}
          axisLine={false}
          width={32}
          allowDecimals={false}
        />
        <ChartTooltip content={<ChartTooltipContent />} />
        <ChartLegend content={<ChartLegendContent />} />
        {KEYS.map((k) => (
          <Area
            key={k}
            dataKey={k}
            type="monotone"
            stackId="a"
            stroke={`var(--color-${k})`}
            fill={`var(--color-${k})`}
            fillOpacity={0.4}
          />
        ))}
      </AreaChart>
    </ChartContainer>
  );
}
