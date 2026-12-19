// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Hamza A.

"use client";

import {
  type ColumnDef,
  FlexRender,
  type RowData,
  tableFeatures,
  useTable,
} from "@tanstack/react-table";
import { ArrowDownIcon, ArrowUpDownIcon, ArrowUpIcon } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { Pagination } from "@/components/common/pagination";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";

function SortIcon({ active, desc }: { active: boolean; desc: boolean }) {
  if (!active) return <ArrowUpDownIcon className="size-3 opacity-50" />;
  if (desc) return <ArrowDownIcon className="size-3" />;
  return <ArrowUpIcon className="size-3" />;
}

const _features = tableFeatures({});

export function DataTable<TData extends RowData>({
  columns,
  data,
  onRowClick,
  empty,
  sortAccessors,
  footer,
  paginate,
}: {
  columns: ColumnDef<typeof _features, TData>[];
  data: TData[];
  onRowClick?: (row: TData) => void;
  empty?: React.ReactNode;
  /** Column id -> value used for client-side sorting of the loaded rows. */
  sortAccessors?: Record<string, (row: TData) => string | number | null>;
  footer?: React.ReactNode;
  /**
   * Opt-in client-side pages over the sorted, loaded rows. For cursor APIs,
   * `hasMore` keeps Next enabled and `onLoadMore` fetches the next API page.
   * Changing `resetKey` (e.g. the active filters) goes back to page 1.
   */
  paginate?: {
    hasMore: boolean;
    loading: boolean;
    onLoadMore: () => Promise<unknown> | undefined;
    resetKey?: string;
    defaultPageSize?: number;
  };
}) {
  const [sort, setSort] = useState<{ id: string; desc: boolean } | null>(null);
  const sorted = useMemo(() => {
    const accessor = sort ? sortAccessors?.[sort.id] : undefined;
    if (!sort || !accessor) return data;
    const dir = sort.desc ? -1 : 1;
    return [...data].sort((a, b) => {
      const va = accessor(a);
      const vb = accessor(b);
      if (va === vb) return 0;
      if (va === null) return 1;
      if (vb === null) return -1;
      return va < vb ? -dir : dir;
    });
  }, [data, sort, sortAccessors]);
  const [page, setPage] = useState(0);
  const [pageSize, setPageSize] = useState(paginate?.defaultPageSize ?? 25);
  const pageCount = Math.max(1, Math.ceil(sorted.length / pageSize));
  const visible = paginate
    ? sorted.slice(page * pageSize, (page + 1) * pageSize)
    : sorted;
  const resetKey = paginate?.resetKey;
  useEffect(() => setPage(0), [resetKey, sort, pageSize]);
  useEffect(() => {
    if (page > pageCount - 1 && !paginate?.loading) setPage(pageCount - 1);
  }, [page, pageCount, paginate?.loading]);

  const table = useTable<typeof _features, TData>({
    features: _features,
    columns,
    data: visible,
  });

  function toggleSort(id: string) {
    setSort((cur) => {
      if (!cur || cur.id !== id) return { id, desc: true };
      if (cur.desc) return { id, desc: false };
      return null;
    });
  }
  const rows = table.getRowModel().rows;

  return (
    <div className="rounded-md border">
      <Table>
        <TableHeader>
          {table.getHeaderGroups().map((hg) => (
            <TableRow key={hg.id}>
              {hg.headers.map((h) => (
                <TableHead key={h.id} className="h-9 text-xs">
                  {h.isPlaceholder ? null : sortAccessors?.[h.column.id] ? (
                    <button
                      type="button"
                      className="inline-flex items-center gap-1 hover:text-foreground"
                      onClick={() => toggleSort(h.column.id)}
                    >
                      <FlexRender header={h} />
                      <SortIcon
                        active={sort?.id === h.column.id}
                        desc={sort?.desc ?? false}
                      />
                    </button>
                  ) : (
                    <FlexRender header={h} />
                  )}
                </TableHead>
              ))}
            </TableRow>
          ))}
        </TableHeader>
        <TableBody>
          {rows.length === 0 ? (
            <TableRow>
              <TableCell colSpan={columns.length} className="h-24 text-center">
                {empty ?? (
                  <span className="text-muted-foreground">No results</span>
                )}
              </TableCell>
            </TableRow>
          ) : (
            rows.map((row) => (
              <TableRow
                key={row.id}
                className={onRowClick ? "cursor-pointer" : undefined}
                onClick={
                  onRowClick ? () => onRowClick(row.original) : undefined
                }
              >
                {row.getAllCells().map((cell) => (
                  <TableCell key={cell.id} className="py-2">
                    <FlexRender cell={cell} />
                  </TableCell>
                ))}
              </TableRow>
            ))
          )}
        </TableBody>
      </Table>
      {footer}
      {paginate && sorted.length > 0 ? (
        <div className="border-t px-3 py-2">
          <Pagination
            page={page}
            pageSize={pageSize}
            total={sorted.length}
            hasMore={paginate.hasMore}
            loading={paginate.loading}
            onPage={setPage}
            onPageSize={setPageSize}
            onLoadMore={() => {
              const r = paginate.onLoadMore();
              if (r) r.then(() => setPage((p) => p + 1));
            }}
          />
        </div>
      ) : null}
    </div>
  );
}
