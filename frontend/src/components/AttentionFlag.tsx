import { useEffect, useId, useState } from "react";
import type { MouseEvent } from "react";

import type { ContractListItem } from "../api/types";
import { WarningIcon } from "./icons";

/** Attention conditions from PRODUCT.md: missing Procurement Owner, notice period over 90 days. */
export function attentionItems(c: ContractListItem): string[] {
  const items: string[] = [];
  if (!c.procurement_owner) items.push("No owner · alerts to shared mailbox");
  if (c.has_notice_period_warning) items.push("Notice period exceeds 90 days");
  return items;
}

interface TipPosition {
  top: number;
  left: number;
}

/**
 * Warning icon shown beside the contract ID when the contract needs attention.
 * The messages appear on hover, on keyboard focus, and on tap. Rows without
 * conditions get an empty slot of the same width so IDs stay aligned.
 */
export function AttentionFlag({ contract }: { contract: ContractListItem }) {
  const tipId = useId();
  const [tip, setTip] = useState<TipPosition | null>(null);
  const items = attentionItems(contract);

  // A fixed-position tooltip would drift if the page or table scrolls; close it instead.
  useEffect(() => {
    if (!tip) return;
    const close = () => setTip(null);
    window.addEventListener("scroll", close, true);
    window.addEventListener("resize", close);
    return () => {
      window.removeEventListener("scroll", close, true);
      window.removeEventListener("resize", close);
    };
  }, [tip]);

  if (items.length === 0) return <span className="attention-flag attention-flag--empty" aria-hidden="true" />;

  // Fixed positioning keeps the tooltip clear of the table's scroll container.
  const show = (el: HTMLElement) => {
    const rect = el.getBoundingClientRect();
    setTip({ top: rect.bottom + 6, left: rect.left });
  };
  const hide = () => setTip(null);

  return (
    <>
      <button
        type="button"
        className="attention-flag"
        aria-label={`Needs attention: ${items.join("; ")}`}
        aria-describedby={tip ? tipId : undefined}
        onMouseEnter={(e) => show(e.currentTarget)}
        onMouseLeave={hide}
        onFocus={(e) => show(e.currentTarget)}
        onBlur={hide}
        onKeyDown={(e) => e.key === "Escape" && hide()}
        // Tapping shows the messages instead of opening the contract.
        onClick={(e: MouseEvent<HTMLButtonElement>) => {
          e.stopPropagation();
          show(e.currentTarget);
        }}
      >
        <WarningIcon className="attention-flag__icon" />
      </button>
      {tip && (
        <span role="tooltip" id={tipId} className="attention-tip" style={{ top: tip.top, left: tip.left }}>
          <span className="attention-tip__title">Needs attention</span>
          <ul>
            {items.map((text) => (
              <li key={text}>{text}</li>
            ))}
          </ul>
        </span>
      )}
    </>
  );
}
