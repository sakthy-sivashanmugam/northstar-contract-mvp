import type { ContractListItem } from "../api/types";
import { statusLabel, statusTone } from "../lib/buckets";

export function StatusPill({ contract }: { contract: Pick<ContractListItem, "status"> }) {
  return <span className={`pill tone-${statusTone(contract)}`}>{statusLabel(contract)}</span>;
}
