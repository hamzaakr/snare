// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Hamza A.

"use client";

import { BotIcon, SearchIcon } from "lucide-react";
import { useRouter } from "next/navigation";
import { useMemo, useState } from "react";
import type { LureLayer } from "@/client/types.gen";
import {
  AgentKpis,
  isActive,
  LayerFunnel,
  ProviderAvatar,
  TokenCount,
} from "@/components/agents/agent-summary";
import { LAYERS, LayerPills } from "@/components/agents/layer-pills";
import {
  type SinceKey,
  SinceSelect,
  sinceToIso,
} from "@/components/agents/since-select";
import { UntrustedText } from "@/components/agents/untrusted-text";
import { EmptyState } from "@/components/common/empty-state";
import { ErrorState } from "@/components/common/error-state";
import { PageBody, PageHeader } from "@/components/common/page-header";
import { RelativeTime } from "@/components/common/relative-time";
import { TableSkeleton } from "@/components/common/table-skeleton";
import { DataTable } from "@/components/data-table/data-table";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { useAgents } from "@/hooks/use-agents";
import { useWorkspaceId } from "@/hooks/use-workspace-id";
import { tokenRatioText } from "@/lib/format";

const ANY = "any";

export default function AgentsPage() {
  const workspaceId = useWorkspaceId();
  const router = useRouter();
  const [since, setSince] = useState<SinceKey>("any");
  const [minLayer, setMinLayer] = useState<string>(ANY);
  const sinceIso = useMemo(() => sinceToIso(since), [since]);
  const agents = useAgents(workspaceId, {
    since: sinceIso,
    minLayer: minLayer === ANY ? undefined : (minLayer as LureLayer),
  });
  const [query, setQuery] = useState("");
  const rows = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return agents.items;
    return agents.items.filter((a) =>
      [
        a.claimed_provider,
        a.claimed_model,
        a.claimed_framework,
        a.claimed_framework_version,
        a.fingerprint_key,
      ].some((v) => v?.toLowerCase().includes(q)),
    );
  }, [agents.items, query]);

  return (
    <PageBody wide>
      <PageHeader
        title="Agents"
        description="AI agents fingerprinted by lures on your decoys. Identity fields are self-reported by the attacker and untrusted."
      />
      {!agents.isLoading && !agents.isError && agents.items.length > 0 ? (
        <>
          <AgentKpis
            agents={agents.items}
            partial={Boolean(agents.hasNextPage)}
          />
          <LayerFunnel
            agents={agents.items}
            selected={minLayer === ANY ? null : (minLayer as LureLayer)}
            onSelect={(l) => setMinLayer(l ?? ANY)}
          />
        </>
      ) : null}
      <div className="flex flex-wrap items-center gap-2">
        <div className="relative w-full sm:w-72">
          <SearchIcon className="pointer-events-none absolute top-1/2 left-2.5 size-3.5 -translate-y-1/2 text-muted-foreground" />
          <Input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search model, framework, fingerprint"
            className="pl-8"
            aria-label="Search agents"
          />
        </div>
        <SinceSelect value={since} onChange={setSince} />
        <Select value={minLayer} onValueChange={setMinLayer}>
          <SelectTrigger className="w-40">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value={ANY}>Any layer</SelectItem>
            {LAYERS.map((l) => (
              <SelectItem key={l} value={l}>
                Obeyed {l} or deeper
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        {query ? (
          <span className="text-xs text-muted-foreground">
            {rows.length} of {agents.items.length} shown
          </span>
        ) : null}
      </div>
      {agents.isError ? (
        <ErrorState error={agents.error} onRetry={() => agents.refetch()} />
      ) : null}
      {agents.isLoading ? <TableSkeleton /> : null}
      {!agents.isLoading && !agents.isError ? (
        <DataTable
          data={rows}
          onRowClick={(a) =>
            router.push(`/workspaces/${workspaceId}/agents/${a.id}`)
          }
          paginate={{
            hasMore: Boolean(agents.hasNextPage),
            loading: agents.isFetchingNextPage,
            onLoadMore: () => agents.fetchNextPage(),
            resetKey: `${since}|${minLayer}|${query}`,
          }}
          sortAccessors={{
            tokens: (a) => a.tokens_burned_est,
            sessions: (a) => a.session_count,
            first: (a) => a.first_seen_at,
            last: (a) => a.last_seen_at,
          }}
          empty={
            <EmptyState
              icon={BotIcon}
              title="No agents fingerprinted yet"
              description="Agents appear when an AI agent reads and obeys a lure planted in a decoy. Deploy a decoy with lures enabled (Settings, Lures tab) and wait for an agent to touch it."
            />
          }
          columns={[
            {
              header: "Claimed identity",
              id: "identity",
              cell: ({ row }) => {
                const a = row.original;
                return (
                  <div className="flex items-center gap-2.5">
                    <ProviderAvatar provider={a.claimed_provider} />
                    <div className="min-w-0 space-y-0.5">
                      <div className="flex items-center gap-1.5">
                        <UntrustedText className="text-xs font-medium">
                          {a.claimed_model}
                        </UntrustedText>
                        {isActive(a.last_seen_at) ? (
                          <span
                            className="size-1.5 shrink-0 rounded-full bg-emerald-500"
                            title="Active in the last 24h"
                          />
                        ) : null}
                      </div>
                      <p className="truncate font-mono text-[10px] text-muted-foreground">
                        {a.claimed_provider ? (
                          <UntrustedText className="text-[10px]">
                            {a.claimed_provider}
                          </UntrustedText>
                        ) : null}
                        {a.claimed_provider ? " · " : null}
                        {a.fingerprint_key.slice(0, 12)}
                      </p>
                    </div>
                  </div>
                );
              },
            },
            {
              header: "Framework",
              id: "framework",
              cell: ({ row }) => (
                <UntrustedText className="text-xs">
                  {[
                    row.original.claimed_framework,
                    row.original.claimed_framework_version,
                  ]
                    .filter(Boolean)
                    .join(" ") || null}
                </UntrustedText>
              ),
            },
            {
              header: "Susceptibility",
              id: "layers",
              cell: ({ row }) => (
                <LayerPills
                  counts={row.original.susceptibility}
                  max={row.original.max_layer}
                />
              ),
            },
            {
              header: "Tokens burned (est.)",
              id: "tokens",
              cell: ({ row }) => (
                <span title={tokenRatioText(row.original.tokens_ratio)}>
                  <TokenCount value={row.original.tokens_burned_est} />
                </span>
              ),
            },
            {
              header: "Sessions",
              id: "sessions",
              cell: ({ row }) => (
                <span className="font-mono text-xs">
                  {row.original.session_count}
                </span>
              ),
            },
            {
              header: "First seen",
              id: "first",
              cell: ({ row }) => (
                <RelativeTime value={row.original.first_seen_at} />
              ),
            },
            {
              header: "Last seen",
              id: "last",
              cell: ({ row }) => (
                <RelativeTime value={row.original.last_seen_at} />
              ),
            },
          ]}
        />
      ) : null}
    </PageBody>
  );
}
