import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";

import { getExpirySummary, listAllContracts } from "../api/contracts";
import { getLookups } from "../api/lookups";
import { BucketTabs } from "../components/BucketTabs";
import { ContractPanel } from "../components/ContractPanel";
import { CreateContractDialog } from "../components/CreateContractDialog";
import { ContractTable } from "../components/ContractTable";
import { FilterBar } from "../components/FilterBar";
import { Pager } from "../components/Pager";
import { EmptyState, ErrorState, TableSkeleton } from "../components/states/TableStates";
import { TopBar } from "../components/TopBar";
import { useApi } from "../hooks/useApi";
import { PAGE_SIZE_OPTIONS, useContractQuery } from "../hooks/useContractQuery";
import { tabById, tabLabel } from "../lib/buckets";

const TABLE_REGION_ID = "contracts-region";

export function WorkspacePage() {
  const navigate = useNavigate();
  const [createOpen, setCreateOpen] = useState(false);
  const [createdMessage, setCreatedMessage] = useState("");
  const { contractId: contractParam } = useParams();
  const { query, apiParams, queryString, update, clearFilters, rangeError, hasFilters } = useContractQuery();

  const panelOpen = contractParam !== undefined;
  const parsedId = Number(contractParam);
  const contractId = panelOpen && Number.isInteger(parsedId) && parsedId > 0 ? parsedId : null;

  const summary = useApi(getExpirySummary, "summary");
  const lookups = useApi(getLookups, "lookups");
  // All matching contracts load once per tab/search/filter change (useApi refetches only
  // when the key changes); changing page or page size just slices this list.
  const listKey = rangeError ? null : JSON.stringify(apiParams);
  const list = useApi((signal) => listAllContracts(apiParams, signal), listKey);

  const suffix = queryString ? `?${queryString}` : "";
  const lastOpened = useRef<number | null>(null);

  const openContract = useCallback(
    (id: number) => {
      lastOpened.current = id;
      navigate(`/contracts/${id}${suffix}`);
    },
    [navigate, suffix],
  );

  const closePanel = useCallback(() => {
    navigate(`/contracts${suffix}`);
  }, [navigate, suffix]);

  // When the panel closes, return focus to the row's link it was opened from.
  useEffect(() => {
    if (panelOpen || lastOpened.current === null) return;
    document.querySelector<HTMLAnchorElement>(`a[data-contract-id="${lastOpened.current}"]`)?.focus();
  }, [panelOpen]);

  useEffect(() => {
    if (contractId !== null) lastOpened.current = contractId;
  }, [contractId]);

  const tab = tabById(query.tab);
  const total = list.data?.length ?? 0;
  const pageItems = useMemo(
    () => (list.data ?? []).slice((query.page - 1) * query.pageSize, query.page * query.pageSize),
    [list.data, query.page, query.pageSize],
  );
  const tableRegion = useRef<HTMLElement>(null);

  // A page past the end (old link, or filters shrank the results) jumps to the last page.
  // Only judged against results for the current query, never the previous one's total.
  const listCurrent = list.data !== null && list.dataKey === listKey;
  useEffect(() => {
    if (!listCurrent || total === 0) return;
    const lastPage = Math.ceil(total / query.pageSize);
    if (query.page > lastPage) update({ page: lastPage });
  }, [listCurrent, total, query.page, query.pageSize, update]);

  const goToPage = useCallback(
    (page: number) => {
      update({ page });
      const region = tableRegion.current;
      if (region && region.getBoundingClientRect().top < 0) region.scrollIntoView({ block: "start" });
    },
    [update],
  );
  const firstLoad = list.loading && !list.data;

  const emptyMessage = hasFilters
    ? "No contracts match these filters."
    : query.tab === "all"
      ? "There are no contracts yet."
      : `No contracts in “${tabLabel(tab)}”.`;

  const contractCreated = useCallback((contractId: string) => {
    setCreateOpen(false);
    setCreatedMessage(`Contract ${contractId} added.`);
    list.reload();
    summary.reload();
    lookups.reload();
  }, [list.reload, summary.reload, lookups.reload]);

  return (
    <div className="app">
      <TopBar />
      <div className={`workspace${panelOpen ? " workspace--panel" : ""}`}>
        <main className="workspace__main">
          <div className="workspace__head">
            <div>
              <h1>Supplier contracts</h1>
              <p className="result-count" aria-live="polite">
                {list.data && !rangeError
                  ? `${total} ${total === 1 ? "contract" : "contracts"} · soonest expiry first`
                  : " "}
              </p>
            </div>
            <button type="button" className="btn btn--primary" onClick={() => setCreateOpen(true)}>
              Add contract
            </button>
          </div>
          <p className="visually-hidden" role="status" aria-live="polite">{createdMessage}</p>

          <FilterBar
            query={query}
            lookups={lookups.data}
            hasFilters={hasFilters}
            rangeError={rangeError}
            onChange={update}
            onClear={clearFilters}
          />

          <BucketTabs
            active={query.tab}
            summary={summary.data}
            panelId={TABLE_REGION_ID}
            onSelect={(id) => update({ tab: id })}
          />

          <section
            ref={tableRegion}
            id={TABLE_REGION_ID}
            className="drawer"
            role="tabpanel"
            aria-labelledby={`tab-${query.tab}`}
          >
            {rangeError ? (
              <EmptyState message="Fix the expiry date range to see contracts." onClear={null} />
            ) : list.error ? (
              <ErrorState message={list.error.message} onRetry={list.reload} />
            ) : firstLoad ? (
              <TableSkeleton />
            ) : list.data && list.data.length === 0 ? (
              <EmptyState
                message={emptyMessage}
                onClear={hasFilters || query.tab !== "all" ? clearFilters : null}
              />
            ) : list.data ? (
              <ContractTable
                items={pageItems}
                selectedId={contractId}
                queryString={queryString}
                busy={list.loading}
                onOpen={openContract}
              />
            ) : null}
          </section>

          {list.data && !rangeError && (
            <Pager
              page={query.page}
              pageSize={query.pageSize}
              pageSizeOptions={PAGE_SIZE_OPTIONS}
              total={total}
              busy={list.loading}
              onPage={goToPage}
              onPageSize={(pageSize) => update({ pageSize })}
            />
          )}
        </main>

        {panelOpen && (
          <ContractPanel
            contractId={contractId}
            onClose={closePanel}
            onStatusChanged={() => {
              list.reload();
            }}
          />
        )}
      </div>
      {createOpen && (
        <CreateContractDialog
          lookups={lookups.data}
          onClose={() => setCreateOpen(false)}
          onCreated={contractCreated}
        />
      )}
    </div>
  );
}
