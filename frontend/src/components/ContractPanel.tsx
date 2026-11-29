import { useCallback, useEffect, useRef } from "react";
import type { RefObject } from "react";

import { getContract } from "../api/contracts";
import type { AlertHistoryItem, ContractDetail, RenewalType, UserRef } from "../api/types";
import { useApi } from "../hooks/useApi";
import { contractTone, expiryNotice } from "../lib/buckets";
import { describeDays, formatDate, formatDateTime, formatMoney } from "../lib/format";
import { CloseIcon, MailboxIcon, WarningIcon } from "./icons";
import { ExpiryNotice } from "./ExpiryNotice";
import { StatusEditor } from "./StatusEditor";
import { StatusPill } from "./StatusPill";

interface Props {
  contractId: number | null; // null = the URL id was not a valid number
  onClose: () => void;
  /** Called after the contract's status is changed, so the list can refresh. */
  onStatusChanged: () => void;
}

const RENEWAL_LABELS: Record<RenewalType, string> = {
  AUTO_RENEWAL: "Auto renewal",
  MANUAL_RENEWAL: "Manual renewal",
  NO_RENEWAL: "No renewal",
};

export function ContractPanel({ contractId, onClose, onStatusChanged }: Props) {
  const fetcher = useCallback((signal: AbortSignal) => getContract(contractId ?? 0, signal), [contractId]);
  const { data, error, loading, reload } = useApi(fetcher, contractId === null ? null : `contract:${contractId}`);
  const headingRef = useRef<HTMLHeadingElement>(null);

  const current = data && data.id === contractId ? data : null;
  const notFound = contractId === null || error?.status === 404 || error?.status === 422;

  // Move focus into the panel when a contract opens, so keyboard and screen-reader users land on it.
  useEffect(() => {
    if (current) headingRef.current?.focus();
  }, [current]);

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      if (event.key === "Escape") onClose();
    }
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose]);

  return (
    <aside className="panel" aria-labelledby="panel-heading" aria-busy={loading || undefined}>
      <button type="button" className="panel__close btn btn--icon" onClick={onClose} aria-label="Close details">
        <CloseIcon />
      </button>

      {notFound ? (
        <div className="panel__state">
          <h2 id="panel-heading" ref={headingRef} tabIndex={-1}>
            Contract not found
          </h2>
          <p>This contract doesn&rsquo;t exist. It may have been removed, or the link is wrong.</p>
        </div>
      ) : error ? (
        <div className="panel__state" role="alert">
          <h2 id="panel-heading" ref={headingRef} tabIndex={-1}>
            Details couldn&rsquo;t be loaded
          </h2>
          <p>{error.message}</p>
          <button type="button" className="btn" onClick={reload}>
            Try again
          </button>
        </div>
      ) : !current ? (
        <div className="panel__state">
          <h2 id="panel-heading" className="visually-hidden">
            Loading contract details
          </h2>
          <div className="skeleton" aria-hidden="true">
            <span className="skeleton__bar skeleton__bar--mid" />
            <span className="skeleton__bar" />
            <span className="skeleton__bar skeleton__bar--short" />
          </div>
        </div>
      ) : (
        <PanelBody
          contract={current}
          headingRef={headingRef}
          onStatusSaved={() => {
            reload();
            onStatusChanged();
          }}
        />
      )}
    </aside>
  );
}

function PanelBody({
  contract: c,
  headingRef,
  onStatusSaved,
}: {
  contract: ContractDetail;
  headingRef: RefObject<HTMLHeadingElement>;
  onStatusSaved: () => void;
}) {
  return (
    <div className="panel__body">
      <header className="panel__header">
        <h2 id="panel-heading" ref={headingRef} tabIndex={-1}>
          {c.title}
        </h2>
        <p className="panel__meta">
          <span className="panel__id">{c.contract_id}</span> &middot; {c.category}
        </p>
        <p className="panel__supplier">{c.supplier.name}</p>
      </header>

      <section className={`expiry tone-${contractTone(c)}`} aria-label="Expiry">
        <p className="expiry__days">{describeDays(c.days_remaining)}</p>
        <p className="expiry__line">
          <StatusPill contract={c} /> <span>Ends {formatDate(c.end_date)}</span>
        </p>
        {expiryNotice(c) && (
          <p className="expiry__notice">
            <ExpiryNotice contract={c} />
          </p>
        )}
      </section>

      <section className="panel__section" aria-labelledby="sec-status">
        <h3 id="sec-status">Status</h3>
        <StatusEditor contract={c} onSaved={onStatusSaved} />
      </section>

      {c.notice_period_warning && (
        <p className="callout">
          <WarningIcon className="callout__icon" />
          <span>{c.notice_period_warning}</span>
        </p>
      )}

      <section className="panel__section" aria-labelledby="sec-terms">
        <h3 id="sec-terms">Dates and terms</h3>
        <dl className="facts">
          <dt>Start date</dt>
          <dd>{formatDate(c.start_date)}</dd>
          <dt>End date</dt>
          <dd>{formatDate(c.end_date)}</dd>
          <dt>Notice period</dt>
          <dd>
            {c.notice_period_days} {c.notice_period_days === 1 ? "day" : "days"}
          </dd>
          <dt>Renewal</dt>
          <dd>{RENEWAL_LABELS[c.renewal_type]}</dd>
          <dt>Contract value</dt>
          <dd>{formatMoney(c.contract_value, c.currency)}</dd>
        </dl>
      </section>

      <section className="panel__section" aria-labelledby="sec-owners">
        <h3 id="sec-owners">Ownership</h3>
        <dl className="facts">
          <dt>Procurement owner</dt>
          <dd>
            <Person person={c.procurement_owner} />
          </dd>
          <dt>Business owner</dt>
          <dd>
            <Person person={c.business_owner} />
          </dd>
        </dl>
        {!c.procurement_owner && (
          <p className="callout callout--neutral">
            <MailboxIcon className="callout__icon" />
            <span>No Procurement Owner is assigned. Expiry alerts go to the shared procurement mailbox.</span>
          </p>
        )}
      </section>

      <section className="panel__section" aria-labelledby="sec-alerts">
        <h3 id="sec-alerts">Alert history</h3>
        {c.alert_history.length === 0 ? (
          <p className="muted">No expiry alert sent yet.</p>
        ) : (
          <ol className="alerts">
            {c.alert_history.map((a) => (
              <AlertRow key={a.id} alert={a} />
            ))}
          </ol>
        )}
      </section>
    </div>
  );
}

function Person({ person }: { person: UserRef | null }) {
  if (!person) return <span className="text-missing">Not assigned</span>;
  return (
    <>
      {person.full_name}
      <EmailText email={person.email} />
    </>
  );
}

/** Allow a line break only after "@", never mid-word. */
function EmailText({ email }: { email: string }) {
  const at = email.indexOf("@");
  if (at < 0) return <span className="facts__sub">{email}</span>;
  return (
    <span className="facts__sub">
      {email.slice(0, at + 1)}
      <wbr />
      {email.slice(at + 1)}
    </span>
  );
}

const ALERT_STATUS: Record<AlertHistoryItem["status"], string> = {
  SENT: "Sent to email sandbox",
  PENDING: "Pending delivery",
  FAILED: "Delivery failed · will retry on the next alert run",
};

function AlertRow({ alert }: { alert: AlertHistoryItem }) {
  const when = alert.sent_at ?? alert.created_at;
  return (
    <li className={`alerts__item alerts__item--${alert.status.toLowerCase()}`}>
      <p className="alerts__title">90-day expiry alert</p>
      <p>
        {ALERT_STATUS[alert.status]} &middot; <time dateTime={when}>{formatDateTime(when)}</time>
      </p>
      <p className="muted">
        To {alert.recipient_email}
        {alert.used_fallback ? " (shared mailbox fallback)" : ""}
      </p>
    </li>
  );
}
