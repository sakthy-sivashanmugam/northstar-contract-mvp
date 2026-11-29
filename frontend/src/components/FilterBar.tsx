import { useEffect, useState } from "react";

import type { LookupsResponse } from "../api/types";
import type { ContractQuery } from "../hooks/useContractQuery";
import { CONTRACT_STATUSES } from "../lib/buckets";
import { SearchIcon } from "./icons";

interface Props {
  query: ContractQuery;
  lookups: LookupsResponse | null;
  hasFilters: boolean;
  rangeError: string | null;
  onChange: (patch: Partial<ContractQuery>) => void;
  onClear: () => void;
}

const SEARCH_DELAY_MS = 300;

export function FilterBar({ query, lookups, hasFilters, rangeError, onChange, onClear }: Props) {
  const [searchText, setSearchText] = useState(query.search);
  // Phones only: the secondary filters sit behind a "Filters" toggle so contracts reach the first screen.
  const [moreOpen, setMoreOpen] = useState(false);

  // Follow the URL when it changes from elsewhere (Clear filters, Back button).
  useEffect(() => setSearchText(query.search), [query.search]);

  useEffect(() => {
    if (searchText.trim() === query.search) return;
    const timer = window.setTimeout(() => onChange({ search: searchText.trim() }), SEARCH_DELAY_MS);
    return () => window.clearTimeout(timer);
  }, [searchText, query.search, onChange]);

  const activeExtra =
    (query.category ? 1 : 0) + (query.status ? 1 : 0) + (query.owner !== null ? 1 : 0) + (query.endFrom || query.endTo ? 1 : 0);

  return (
    <form className="filters" role="search" aria-label="Filter contracts" onSubmit={(e) => e.preventDefault()}>
      <div className="field field--search">
        <label htmlFor="f-search">Search</label>
        <div className="input-icon">
          <SearchIcon />
          <input
            id="f-search"
            type="search"
            value={searchText}
            maxLength={100}
            placeholder="Contract ID or supplier"
            autoComplete="off"
            onChange={(e) => setSearchText(e.target.value)}
          />
        </div>
      </div>

      <button
        type="button"
        className="btn filters__toggle"
        aria-expanded={moreOpen || Boolean(rangeError)}
        aria-controls="filters-more"
        onClick={() => setMoreOpen((open) => !open)}
      >
        Filters{activeExtra > 0 ? ` (${activeExtra})` : ""}
      </button>

      <div id="filters-more" className={`filters__more${moreOpen || rangeError ? " is-open" : ""}`}>
        <div className="field">
          <label htmlFor="f-category">Category</label>
          <select id="f-category" value={query.category} onChange={(e) => onChange({ category: e.target.value })}>
            <option value="">All categories</option>
            {lookups?.categories.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
        </div>

        <div className="field">
          <label htmlFor="f-status">Status</label>
          <select
            id="f-status"
            value={query.status}
            onChange={(e) => onChange({ status: e.target.value as ContractQuery["status"] })}
          >
            <option value="">All statuses</option>
            {CONTRACT_STATUSES.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </div>

        <div className="field">
          <label htmlFor="f-owner">Procurement owner</label>
          <select
            id="f-owner"
            value={query.owner ?? ""}
            onChange={(e) => onChange({ owner: e.target.value ? Number(e.target.value) : null })}
          >
            <option value="">All owners</option>
            {lookups?.procurement_owners.map((o) => (
              <option key={o.id} value={o.id}>
                {o.full_name}
              </option>
            ))}
          </select>
        </div>

        <div className="field field--range" role="group" aria-labelledby="f-range-label">
          <span id="f-range-label" className="field__label">
            Expiry date
          </span>
          <div className="range">
            <label htmlFor="f-from" className="visually-hidden">
              Ends from
            </label>
            <input
              id="f-from"
              type="date"
              value={query.endFrom}
              max={query.endTo || undefined}
              aria-invalid={rangeError ? true : undefined}
              aria-describedby={rangeError ? "f-range-error" : undefined}
              onChange={(e) => onChange({ endFrom: e.target.value })}
            />
            <span aria-hidden="true">to</span>
            <label htmlFor="f-to" className="visually-hidden">
              Ends to
            </label>
            <input
              id="f-to"
              type="date"
              value={query.endTo}
              min={query.endFrom || undefined}
              aria-invalid={rangeError ? true : undefined}
              aria-describedby={rangeError ? "f-range-error" : undefined}
              onChange={(e) => onChange({ endTo: e.target.value })}
            />
          </div>
        </div>
      </div>

      {hasFilters && (
        <button type="button" className="btn btn--quiet filters__clear" onClick={onClear}>
          Clear filters
        </button>
      )}

      {rangeError && (
        <p id="f-range-error" className="filters__error" role="alert">
          {rangeError}
        </p>
      )}
    </form>
  );
}
