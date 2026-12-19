// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Hamza A.

"use client";

import {
  ChevronLeftIcon,
  ChevronRightIcon,
  ChevronsLeftIcon,
  Loader2Icon,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { cn } from "@/lib/utils";

export const PAGE_SIZES = [10, 25, 50, 100];

/** Page numbers to show: first, last, current +-1, with gaps as null. */
function pageList(page: number, count: number): (number | null)[] {
  const keep = new Set([0, count - 1, page - 1, page, page + 1]);
  const out: (number | null)[] = [];
  for (let i = 0; i < count; i++) {
    if (keep.has(i)) out.push(i);
    else if (out[out.length - 1] !== null) out.push(null);
  }
  return out;
}

/**
 * Pager for cursor-based lists. The API has no total count, so `total` is
 * what is loaded so far and `hasMore` adds a "+" and keeps Next enabled:
 * going past the last loaded page asks the caller to fetch the next one.
 */
export function Pagination({
  page,
  pageSize,
  total,
  hasMore,
  loading,
  onPage,
  onPageSize,
  onLoadMore,
}: {
  page: number;
  pageSize: number;
  total: number;
  hasMore: boolean;
  loading: boolean;
  onPage: (page: number) => void;
  onPageSize: (size: number) => void;
  onLoadMore: () => void;
}) {
  const count = Math.max(1, Math.ceil(total / pageSize));
  const from = total === 0 ? 0 : page * pageSize + 1;
  const to = Math.min(total, (page + 1) * pageSize);
  const last = page >= count - 1;

  function next() {
    if (!last) onPage(page + 1);
    else if (hasMore) onLoadMore();
  }

  return (
    <div className="flex flex-wrap items-center justify-between gap-3 text-xs text-muted-foreground">
      <div className="flex items-center gap-2">
        <span>Rows per page</span>
        <Select
          value={String(pageSize)}
          onValueChange={(v) => onPageSize(Number(v))}
        >
          <SelectTrigger size="sm" className="h-8 w-[72px]">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {PAGE_SIZES.map((n) => (
              <SelectItem key={n} value={String(n)}>
                {n}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      <div className="flex items-center gap-3">
        <span className="tabular-nums">
          {from}-{to} of {total}
          {hasMore ? "+" : ""}
        </span>
        <div className="flex items-center gap-1">
          <Button
            size="icon"
            variant="ghost"
            className="size-8"
            disabled={page === 0}
            onClick={() => onPage(0)}
            aria-label="First page"
          >
            <ChevronsLeftIcon />
          </Button>
          <Button
            size="icon"
            variant="ghost"
            className="size-8"
            disabled={page === 0}
            onClick={() => onPage(page - 1)}
            aria-label="Previous page"
          >
            <ChevronLeftIcon />
          </Button>
          {pageList(page, count).map((p, i) =>
            p === null ? (
              <span key={`gap-${i}`} className="px-1">
                …
              </span>
            ) : (
              <Button
                key={p}
                size="sm"
                variant={p === page ? "default" : "ghost"}
                className={cn("h-8 min-w-8 px-2 tabular-nums")}
                onClick={() => onPage(p)}
                aria-current={p === page ? "page" : undefined}
              >
                {p + 1}
              </Button>
            ),
          )}
          {hasMore ? <span className="px-1">…</span> : null}
          <Button
            size="icon"
            variant="ghost"
            className="size-8"
            disabled={(last && !hasMore) || loading}
            onClick={next}
            aria-label={last && hasMore ? "Load the next page" : "Next page"}
          >
            {loading ? (
              <Loader2Icon className="animate-spin" />
            ) : (
              <ChevronRightIcon />
            )}
          </Button>
        </div>
      </div>
    </div>
  );
}
