// The workspace tabs and how each maps onto the API's status / bucket filters.
// Status and bucket are always computed by the backend; this file only labels them.

import type { ContractListItem, ContractListParams, ExpirySummary } from "../api/types";

export type TabId = "all" | "0_30" | "31_60" | "61_90" | "active" | "expired";

/** Visual tone; each maps to a colour token family in tokens.css. */
export type Tone = "neutral" | "red" | "orange" | "ochre" | "green" | "slate";

export interface TabDef {
  id: TabId;
  label: string;
  /** Suffix dropped on narrow screens so all six tabs stay findable ("0–30" + " days"). */
  unit?: string;
  tone: Tone;
  filter: Pick<ContractListParams, "status" | "bucket">;
  count: (summary: ExpirySummary) => number;
}

// Order approved for Stage 4: All, 0–30, 31–60, 61–90, Active, Expired.
export const TABS: readonly TabDef[] = [
  { id: "all", label: "All", tone: "neutral", filter: {}, count: (s) => s.total },
  { id: "0_30", label: "0–30", unit: " days", tone: "red", filter: { bucket: "0_30" }, count: (s) => s.expiring_0_30 },
  { id: "31_60", label: "31–60", unit: " days", tone: "orange", filter: { bucket: "31_60" }, count: (s) => s.expiring_31_60 },
  { id: "61_90", label: "61–90", unit: " days", tone: "ochre", filter: { bucket: "61_90" }, count: (s) => s.expiring_61_90 },
  { id: "active", label: "Active", tone: "green", filter: { status: "ACTIVE" }, count: (s) => s.active },
  { id: "expired", label: "Expired", tone: "slate", filter: { status: "EXPIRED" }, count: (s) => s.expired },
];

export function isTabId(value: string | null): value is TabId {
  return TABS.some((t) => t.id === value);
}

export function tabLabel(tab: TabDef): string {
  return `${tab.label}${tab.unit ?? ""}`;
}

export function tabById(id: TabId): TabDef {
  return TABS.find((t) => t.id === id) ?? TABS[0]!;
}

/** Tone and label for a contract, from the backend-derived status and bucket. */
export function contractTone(c: Pick<ContractListItem, "expiry_status" | "expiry_bucket">): Tone {
  if (c.expiry_status === "EXPIRED") return "slate";
  if (c.expiry_status === "ACTIVE") return "green";
  if (c.expiry_bucket === "0_30") return "red";
  if (c.expiry_bucket === "31_60") return "orange";
  return "ochre";
}

export function statusLabel(c: Pick<ContractListItem, "expiry_status" | "expiry_bucket">): string {
  if (c.expiry_status === "EXPIRED") return "Expired";
  if (c.expiry_status === "ACTIVE") return "Active";
  const range = c.expiry_bucket ? c.expiry_bucket.replace("_", "–") : "";
  return `Expiring · ${range} days`;
}
