import { useEffect, useRef, useState } from "react";
import type { FormEvent } from "react";

import { createContract } from "../api/contracts";
import { ApiError } from "../api/client";
import type { ContractCreate, LookupsResponse } from "../api/types";
import { CloseIcon } from "./icons";

interface Props {
  lookups: LookupsResponse | null;
  onClose: () => void;
  onCreated: (contractId: string) => void;
}

const CURRENCY_OPTIONS: { code: string; label: string }[] = [
  { code: "GBP", label: "British pound" },
  { code: "EUR", label: "Euro" },
  { code: "USD", label: "US dollar" },
  { code: "CHF", label: "Swiss franc" },
  { code: "SEK", label: "Swedish krona" },
  { code: "NOK", label: "Norwegian krone" },
  { code: "DKK", label: "Danish krone" },
  { code: "PLN", label: "Polish zloty" },
  { code: "CAD", label: "Canadian dollar" },
  { code: "AUD", label: "Australian dollar" },
  { code: "NZD", label: "New Zealand dollar" },
  { code: "JPY", label: "Japanese yen" },
  { code: "CNY", label: "Chinese yuan" },
  { code: "HKD", label: "Hong Kong dollar" },
  { code: "SGD", label: "Singapore dollar" },
  { code: "INR", label: "Indian rupee" },
  { code: "AED", label: "UAE dirham" },
  { code: "ZAR", label: "South African rand" },
];

export function CreateContractDialog({ lookups, onClose, onCreated }: Props) {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [startDate, setStartDate] = useState("");

  useEffect(() => {
    dialogRef.current?.showModal();
  }, []);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!lookups) return;
    setSaving(true);
    setError(null);
    const form = new FormData(event.currentTarget);
    const optionalId = (name: string) => {
      const value = String(form.get(name) ?? "");
      return value ? Number(value) : null;
    };
    const value = String(form.get("contract_value") ?? "");
    const body: ContractCreate = {
      title: String(form.get("title") ?? ""),
      category: String(form.get("category") ?? ""),
      supplier_id: Number(form.get("supplier_id")),
      start_date: String(form.get("start_date") ?? ""),
      end_date: String(form.get("end_date") ?? ""),
      currency: String(form.get("currency") ?? ""),
      // Not asked for on the form; the column is required, so store the default.
      renewal_type: "MANUAL_RENEWAL",
      notice_period_days: Number(form.get("notice_period_days")),
      procurement_owner_id: optionalId("procurement_owner_id"),
      business_owner_id: optionalId("business_owner_id"),
      contract_value: value || null,
    };
    try {
      const contract = await createContract(body);
      onCreated(contract.contract_id);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "The contract could not be saved.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <dialog
      ref={dialogRef}
      className="create-dialog"
      aria-labelledby="create-contract-heading"
      onCancel={(event) => {
        event.preventDefault();
        onClose();
      }}
    >
      <header className="create-dialog__header">
        <div>
          <h2 id="create-contract-heading">Add contract</h2>
          <p>Fields marked required must be completed.</p>
        </div>
        <button type="button" className="btn btn--icon" onClick={onClose} aria-label="Close form">
          <CloseIcon />
        </button>
      </header>
      <form className="create-form" onSubmit={submit}>
        <div className="create-form__grid">
          <label className="field">
            <span>Contract ID</span>
            <input defaultValue="Assigned automatically on save" readOnly />
          </label>
          <label className="field">
            <span>Title <span aria-hidden="true">*</span></span>
            <input name="title" required maxLength={255} autoFocus />
          </label>
          <label className="field">
            <span>Category <span aria-hidden="true">*</span></span>
            <input name="category" required maxLength={100} list="contract-categories" />
            <datalist id="contract-categories">
              {lookups?.categories.map((category) => <option key={category} value={category} />)}
            </datalist>
          </label>
          <label className="field">
            <span>Supplier <span aria-hidden="true">*</span></span>
            <select name="supplier_id" required defaultValue="">
              <option value="" disabled>Select a supplier</option>
              {lookups?.suppliers.map((supplier) => (
                <option key={supplier.id} value={supplier.id}>{supplier.name}</option>
              ))}
            </select>
          </label>
          <label className="field">
            <span>Start date <span aria-hidden="true">*</span></span>
            <input type="date" name="start_date" required onChange={(event) => setStartDate(event.currentTarget.value)} />
          </label>
          <label className="field">
            <span>End date <span aria-hidden="true">*</span></span>
            <input type="date" name="end_date" required min={startDate || undefined} />
          </label>
          <label className="field">
            <span>Currency <span aria-hidden="true">*</span></span>
            <select name="currency" required defaultValue="GBP">
              {CURRENCY_OPTIONS.map((option) => (
                <option key={option.code} value={option.code}>{option.code} — {option.label}</option>
              ))}
            </select>
          </label>
          <label className="field">
            <span>Notice period (days) <span aria-hidden="true">*</span></span>
            <input type="number" name="notice_period_days" required min={0} step={1} />
          </label>
          <label className="field">
            <span>Contract value <span className="muted">(optional)</span></span>
            <input type="number" name="contract_value" min={0} step="0.01" />
          </label>
          <label className="field">
            <span>Procurement owner <span className="muted">(optional)</span></span>
            <select name="procurement_owner_id" defaultValue="">
              <option value="">Not assigned</option>
              {lookups?.procurement_owner_options.map((owner) => (
                <option key={owner.id} value={owner.id}>{owner.full_name}</option>
              ))}
            </select>
          </label>
          <label className="field">
            <span>Business owner <span className="muted">(optional)</span></span>
            <select name="business_owner_id" defaultValue="">
              <option value="">Not assigned</option>
              {lookups?.business_owner_options.map((owner) => (
                <option key={owner.id} value={owner.id}>{owner.full_name}</option>
              ))}
            </select>
          </label>
        </div>
        {!lookups && <p className="create-form__error" role="alert">Supplier and owner options could not be loaded.</p>}
        {error && <p className="create-form__error" role="alert">{error}</p>}
        <footer className="create-form__actions">
          <button type="button" className="btn" onClick={onClose} disabled={saving}>Cancel</button>
          <button type="submit" className="btn btn--primary" disabled={saving || !lookups}>
            {saving ? "Saving…" : "Save contract"}
          </button>
        </footer>
      </form>
    </dialog>
  );
}
