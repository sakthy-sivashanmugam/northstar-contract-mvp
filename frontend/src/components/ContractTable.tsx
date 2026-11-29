import type { MouseEvent } from "react";
import { Link } from "react-router-dom";

import type { ContractListItem } from "../api/types";
import { contractTone, expiryNotice } from "../lib/buckets";
import { formatDate, formatDays } from "../lib/format";
import { AttentionCell } from "./AttentionCell";
import { ExpiryNotice } from "./ExpiryNotice";
import { ArrowUpIcon } from "./icons";
import { StatusPill } from "./StatusPill";

interface Props {
  items: ContractListItem[];
  selectedId: number | null;
  queryString: string;
  busy: boolean;
  onOpen: (id: number) => void;
}

export function ContractTable({ items, selectedId, queryString, busy, onOpen }: Props) {
  const suffix = queryString ? `?${queryString}` : "";

  function onRowClick(event: MouseEvent<HTMLTableRowElement>, id: number) {
    // Let real links and text selection behave normally.
    if ((event.target as HTMLElement).closest("a") || window.getSelection()?.toString()) return;
    onOpen(id);
  }

  return (
    <table className="contracts" aria-busy={busy || undefined}>
      <caption className="visually-hidden">Supplier contracts, soonest expiry first</caption>
      <thead>
        <tr>
          <th scope="col" className="col-edge">
            <span className="visually-hidden">Expiry bucket colour</span>
          </th>
          <th scope="col">Contract</th>
          <th scope="col">Supplier</th>
          <th scope="col">Procurement owner</th>
          <th scope="col" aria-sort="ascending">
            <span className="th-sort">
              Expiry date <ArrowUpIcon className="th-sort__icon" />
            </span>
          </th>
          <th scope="col" className="num">
            Days left
          </th>
          <th scope="col">Status</th>
          <th scope="col">Expiry notification</th>
          <th scope="col" className="col-attention">
            Attention
          </th>
        </tr>
      </thead>
      <tbody>
        {items.map((c) => {
          const tone = contractTone(c);
          const selected = c.id === selectedId;
          return (
            <tr
              key={c.id}
              className={`row tone-${tone}${selected ? " is-selected" : ""}`}
              onClick={(e) => onRowClick(e, c.id)}
            >
              <td className="col-edge" aria-hidden="true" />
              <td className="col-contract" data-label="Contract">
                <Link
                  to={`/contracts/${c.id}${suffix}`}
                  className="contract-link"
                  data-contract-id={c.id}
                  aria-current={selected ? "true" : undefined}
                >
                  {c.contract_id}
                </Link>
                <span className="contract-title" title={c.title}>
                  {c.title}
                </span>
              </td>
              <td className="col-supplier" data-label="Supplier">
                <span className="truncate" title={c.supplier.name}>
                  {c.supplier.name}
                </span>
              </td>
              <td data-label="Procurement owner">
                {c.procurement_owner ? (
                  c.procurement_owner.full_name
                ) : (
                  <span className="text-missing">Not assigned</span>
                )}
              </td>
              <td data-label="Expiry date" className="nowrap">
                {formatDate(c.end_date)}
              </td>
              <td data-label="Days left" className={`num days${c.days_remaining < 0 ? " days--past" : ""}`}>
                {formatDays(c.days_remaining)}
              </td>
              <td data-label="Status">
                <StatusPill contract={c} />
              </td>
              <td
                data-label="Expiry notification"
                className={expiryNotice(c) ? undefined : "col-notice--none"}
              >
                <ExpiryNotice contract={c} />
              </td>
              <td
                data-label="Attention"
                className={`col-attention${c.procurement_owner && !c.has_notice_period_warning ? " col-attention--none" : ""}`}
              >
                <AttentionCell contract={c} />
              </td>
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}
