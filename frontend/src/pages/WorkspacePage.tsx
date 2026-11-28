import { useCallback, useEffect, useRef } from "react";
import { useNavigate, useParams } from "react-router-dom";

import { listContracts, getExpirySummary } from "../api/contracts";
import { getLookups } from "../api/lookups";
import { BucketTabs } from "../components/BucketTabs";
import { ContractPanel } from "../components/ContractPanel";
import { ContractTable } from "../components/ContractTable";
import { FilterBar } from "../components/FilterBar";
import { Pager } from "../components/Pager";
import { EmptyState, ErrorState, TableSkeleton } from "../components/states/TableStates";
import { TopBar } from "../components/TopBar";
import { useApi } from "../hooks/useApi";
import { PAGE_SIZE, useContractQuery } from "../hooks/useContractQuery";
import { tabById, tabLabel } from "../lib/buckets";

const TABLE_REGION_ID = "contracts-region";

export function WorkspacePage() {
  const navigate = useNavigate();
  const { contractId: contractParam } = useParams();
  const { query, apiParams, queryString, update, clearFilters, rangeError, hasFilters } = useContractQuery();

  const panelOpen = contractParam !== undefined;
  const parsedId = Number(contractParam);
  const contractId = panelOpen && Number.isInteger(parsedId) && parsedId > 0 ? parsedId : null;

  const summary = useApi(getExpirySummary, "summary");
  const lookups = useApi(getLookups, "lookups");
  // useApi refetches only when the key changes; the key serialises every list parameter.
  const listKey = rangeError ? null : JSON.stringify(apiParams);
  const list = useApi((signal) => listContracts(apiParams, signal), listKey);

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
  const total = list.data?.total ?? 0;
  const firstLoad = list.loading && !list.data;

  const emptyMessage = hasFilters
    ? "No contracts match these filters."
    : query.tab === "all"
      ? "There are no contracts yet."
      : `No contracts in “${tabLabel(tab)}”.`;

  return (
    <div className="app">
      <TopBar />
      <div className={`workspace${panelOpen ? " workspace--panel" : ""}`}>
        <main className="workspace__main">
          <div className="workspace__head">
            <h1>Supplier contracts</h1>
            <p className="result-count" aria-live="polite">
              {list.data && !rangeError
                ? `${total} ${total === 1 ? "contract" : "contracts"} · soonest expiry first`
                : " "}
            </p>
          </div>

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
            ) : list.data && list.data.items.length === 0 ? (
              <EmptyState
                message={emptyMessage}
                onClear={hasFilters || query.tab !== "all" ? clearFilters : null}
              />
            ) : list.data ? (
              <ContractTable
                items={list.data.items}
                selectedId={contractId}
                queryString={queryString}
                busy={list.loading}
                onOpen={openContract}
              />
            ) : null}
          </section>

          {list.data && !rangeError && (
            <Pager page={query.page} pageSize={PAGE_SIZE} total={total} onPage={(page) => update({ page })} />
          )}
        </main>

        {panelOpen && <ContractPanel contractId={contractId} onClose={closePanel} />}
      </div>
    </div>
  );
}
