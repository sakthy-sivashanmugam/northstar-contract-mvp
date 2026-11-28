import type { ContractListItem } from "../api/types";
import { contractTone, statusLabel } from "../lib/buckets";

export function StatusPill({ contract }: { contract: Pick<ContractListItem, "expiry_status" | "expiry_bucket"> }) {
  return <span className={`pill tone-${contractTone(contract)}`}>{statusLabel(contract)}</span>;
}
