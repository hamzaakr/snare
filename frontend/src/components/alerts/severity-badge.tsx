// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Hamza A.

import { BellOffIcon, CheckIcon, EyeIcon, XIcon } from "lucide-react";
import type { AlertStatus, Severity } from "@/client/types.gen";
import { Badge } from "@/components/ui/badge";
import { titleCase } from "@/lib/format";

const SEV_COLOR: Record<Severity, string> = {
  low: "var(--sev-low)",
  medium: "var(--sev-medium)",
  high: "var(--sev-high)",
  critical: "var(--sev-critical)",
};

export function SeverityBadge({ value }: { value: Severity }) {
  return (
    <span className="inline-flex items-center gap-1.5 text-xs font-medium">
      <span
        className="size-2 rounded-full"
        style={{ backgroundColor: SEV_COLOR[value] }}
      />
      {titleCase(value)}
    </span>
  );
}

export function AlertStatusBadge({ value }: { value: AlertStatus }) {
  if (value === "resolved") {
    return (
      <Badge className="gap-1 border-emerald-500/40 bg-emerald-500/15 text-emerald-400">
        <CheckIcon className="size-3" /> Resolved
      </Badge>
    );
  }
  if (value === "false_positive") {
    return (
      <Badge variant="secondary" className="gap-1 text-muted-foreground">
        <XIcon className="size-3" /> False positive
      </Badge>
    );
  }
  if (value === "acknowledged") {
    return (
      <Badge className="gap-1 border-sky-500/40 bg-sky-500/10 text-sky-300">
        <EyeIcon className="size-3" /> Acknowledged
      </Badge>
    );
  }
  if (value === "suppressed") {
    return (
      <Badge
        variant="outline"
        className="gap-1 border-dashed text-muted-foreground"
      >
        <BellOffIcon className="size-3" /> Suppressed
      </Badge>
    );
  }
  return <Badge>{titleCase(value)}</Badge>;
}
