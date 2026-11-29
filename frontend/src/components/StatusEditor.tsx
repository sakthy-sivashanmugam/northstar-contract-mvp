import { useEffect, useId, useState } from "react";

import { ApiError } from "../api/client";
import { updateContractStatus } from "../api/contracts";
import type { ContractDetail, ContractStatus } from "../api/types";
import { CONTRACT_STATUSES } from "../lib/buckets";

interface Props {
  contract: Pick<ContractDetail, "id" | "status" | "allowed_statuses">;
  onSaved: () => void;
}

/**
 * Lets a user set the contract's status. After the end date a chosen status
 * replaces the automatic Expired, and "Expired" is offered to go back to it.
 */
export function StatusEditor({ contract, onSaved }: Props) {
  const selectId = useId();
  // The backend decides which statuses may be chosen; Expired is offered only after the end date.
  const options = CONTRACT_STATUSES.filter((s) => contract.allowed_statuses.includes(s.value));
  const ended = contract.allowed_statuses.includes("EXPIRED");
  const [value, setValue] = useState<ContractStatus>(contract.status);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<{ kind: "error" | "ok"; text: string } | null>(null);

  useEffect(() => setValue(contract.status), [contract.status]);

  async function save() {
    setSaving(true);
    setMessage(null);
    try {
      await updateContractStatus(contract.id, value);
      setMessage({ kind: "ok", text: "Status updated." });
      onSaved();
    } catch (err) {
      setMessage({ kind: "error", text: err instanceof ApiError ? err.message : "The status could not be saved." });
    } finally {
      setSaving(false);
    }
  }

  const unchanged = value === contract.status;
  return (
    <div className="status-editor">
      <label htmlFor={selectId}>Change status</label>
      <div className="status-editor__row">
        <select
          id={selectId}
          value={value}
          disabled={saving}
          onChange={(e) => {
            setValue(e.target.value as ContractStatus);
            setMessage(null);
          }}
        >
          {options.map((s) => (
            <option key={s.value} value={s.value}>
              {s.label}
            </option>
          ))}
        </select>
        <button type="button" className="btn btn--primary" disabled={saving || unchanged} onClick={save}>
          {saving ? "Saving…" : "Save"}
        </button>
      </div>
      {ended && (
        <p className="muted status-editor__note">
          The end date has passed. A status you choose replaces Expired; choose Expired to go back.
        </p>
      )}
      <p
        className={`status-editor__msg${message?.kind === "error" ? " status-editor__msg--error" : ""}`}
        role={message?.kind === "error" ? "alert" : "status"}
      >
        {message?.text ?? ""}
      </p>
    </div>
  );
}
