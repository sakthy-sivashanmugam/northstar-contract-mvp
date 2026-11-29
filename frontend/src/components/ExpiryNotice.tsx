import type { ContractListItem } from "../api/types";
import { expiryNotice } from "../lib/buckets";
import { BellIcon } from "./icons";

/** "Expires in 0–30 days" style notification, shown separately from the status. */
export function ExpiryNotice({
  contract,
}: {
  contract: Pick<ContractListItem, "status" | "expiry_status" | "expiry_bucket">;
}) {
  const notice = expiryNotice(contract);
  if (!notice) return <span className="visually-hidden">None</span>;
  return (
    <span className={`expiry-notice tone-${notice.tone}`}>
      <BellIcon className="expiry-notice__icon" />
      <span>{notice.label}</span>
    </span>
  );
}
