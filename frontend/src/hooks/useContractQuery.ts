// The workspace's list state lives in the URL query string, so tabs, search and
// filters survive opening/closing a contract, browser Back, and shared links.

import { useCallback, useMemo } from "react";
import { useSearchParams } from "react-router-dom";

import type { ContractListParams, ContractStatus } from "../api/types";
import { CONTRACT_STATUSES } from "../lib/buckets";
import { isTabId, tabById, type TabId } from "../lib/buckets";

export const PAGE_SIZE_OPTIONS = [10, 20, 50] as const;
export const DEFAULT_PAGE_SIZE = 20;
const ISO_DATE = /^\d{4}-\d{2}-\d{2}$/;

type StatusFilter = ContractStatus | "";

function isStatusFilter(value: string | null): value is ContractStatus {
  return CONTRACT_STATUSES.some((option) => option.value === value);
}

export interface ContractQuery {
  tab: TabId;
  search: string;
  category: string;
  status: StatusFilter;
  owner: number | null;
  endFrom: string;
  endTo: string;
  page: number;
  pageSize: number;
}

type QueryPatch = Partial<ContractQuery>;

function parse(params: URLSearchParams): ContractQuery {
  const tabRaw = params.get("tab");
  const ownerRaw = Number(params.get("owner"));
  const pageRaw = Number(params.get("page"));
  const sizeRaw = Number(params.get("size"));
  const date = (key: string) => {
    const v = params.get(key) ?? "";
    return ISO_DATE.test(v) ? v : "";
  };
  return {
    tab: isTabId(tabRaw) ? tabRaw : "all",
    search: (params.get("q") ?? "").slice(0, 100),
    category: (params.get("category") ?? "").slice(0, 100),
    status: isStatusFilter(params.get("status")) ? (params.get("status") as ContractStatus) : "",
    owner: Number.isInteger(ownerRaw) && ownerRaw > 0 ? ownerRaw : null,
    endFrom: date("from"),
    endTo: date("to"),
    page: Number.isInteger(pageRaw) && pageRaw > 0 ? pageRaw : 1,
    pageSize: (PAGE_SIZE_OPTIONS as readonly number[]).includes(sizeRaw) ? sizeRaw : DEFAULT_PAGE_SIZE,
  };
}

function serialise(q: ContractQuery): URLSearchParams {
  const out = new URLSearchParams();
  if (q.tab !== "all") out.set("tab", q.tab);
  if (q.search) out.set("q", q.search);
  if (q.category) out.set("category", q.category);
  if (q.status) out.set("status", q.status);
  if (q.owner !== null) out.set("owner", String(q.owner));
  if (q.endFrom) out.set("from", q.endFrom);
  if (q.endTo) out.set("to", q.endTo);
  if (q.page > 1) out.set("page", String(q.page));
  if (q.pageSize !== DEFAULT_PAGE_SIZE) out.set("size", String(q.pageSize));
  return out;
}

export function useContractQuery() {
  const [searchParams, setSearchParams] = useSearchParams();
  const query = useMemo(() => parse(searchParams), [searchParams]);

  /** Apply a change; any change other than paging returns to page 1. */
  const update = useCallback(
    (patch: QueryPatch) => {
      const next: ContractQuery = { ...query, ...patch };
      if (!("page" in patch)) next.page = 1;
      setSearchParams(serialise(next), { replace: !("tab" in patch) && !("page" in patch) });
    },
    [query, setSearchParams],
  );

  // Clears tab, search and filters; the reader's rows-per-page choice is kept.
  const clearFilters = useCallback(() => {
    const next = new URLSearchParams();
    if (query.pageSize !== DEFAULT_PAGE_SIZE) next.set("size", String(query.pageSize));
    setSearchParams(next);
  }, [query.pageSize, setSearchParams]);

  const rangeError =
    query.endFrom && query.endTo && query.endFrom > query.endTo
      ? "The ‘Ends from’ date must be on or before the ‘Ends to’ date."
      : null;

  const tab = tabById(query.tab);

  // Filters only: paging happens in the browser over the full result set.
  const apiParams: Omit<ContractListParams, "page" | "page_size"> = {
    search: query.search || undefined,
    category: query.category || undefined,
    procurement_owner_id: query.owner ?? undefined,
    end_date_from: query.endFrom || undefined,
    end_date_to: query.endTo || undefined,
    contract_status: query.status || undefined,
    ...tab.filter,
  };

  const hasFilters = Boolean(
    query.search || query.category || query.status || query.owner !== null || query.endFrom || query.endTo,
  );

  return {
    query,
    apiParams,
    queryString: searchParams.toString(),
    update,
    clearFilters,
    rangeError,
    hasFilters,
  };
}
