import type { ContractListItem } from "../api/types";
import { WarningIcon } from "./icons";

/** Attention conditions from PRODUCT.md: missing Procurement Owner, notice period over 90 days. */
export function attentionItems(c: ContractListItem): string[] {
  const items: string[] = [];
  if (!c.procurement_owner) items.push("No owner · alerts to shared mailbox");
  if (c.has_notice_period_warning) items.push("Notice period exceeds 90 days");
  return items;
}

export function AttentionCell({ contract }: { contract: ContractListItem }) {
  const items = attentionItems(contract);
  if (items.length === 0) return <span className="visually-hidden">None</span>;
  return (
    <ul className="attention">
      {items.map((text) => (
        <li key={text}>
          <WarningIcon className="attention__icon" />
          <span>{text}</span>
        </li>
      ))}
    </ul>
  );
}
