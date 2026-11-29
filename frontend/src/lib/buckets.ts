// The workspace tabs and how each maps onto the API's status / bucket filters.
// Status and bucket are always computed by the backend; this file only labels them.

import type { ContractListItem, ContractListParams, ContractStatus, ExpirySummary } from "../api/types";

export type TabId = "all" | "0_30" | "31_60" | "61_90" | "active" | "expired";

/** Visual tone; each maps to a colour token family in tokens.css. */
export type Tone = "neutral" | "red" | "orange" | "ochre" | "green" | "slate" | "blue" | "violet";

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
  // Over 90 days to expiry (expiry window, not the user-set "Active" status).
  { id: "active", label: "Over 90", unit: " days", tone: "green", filter: { status: "ACTIVE" }, count: (s) => s.active },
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
/** Row-edge / expiry-block tone. Terminated contracts are not tracked for expiry, so they take their status tone. */
export function contractTone(c: Pick<ContractListItem, "status" | "expiry_status" | "expiry_bucket">): Tone {
  if (c.status === "TERMINATED") return statusTone(c);
  if (c.expiry_status === "EXPIRED") return "slate";
  if (c.expiry_status === "ACTIVE") return "green";
  if (c.expiry_bucket === "0_30") return "red";
  if (c.expiry_bucket === "31_60") return "orange";
  return "ochre";
}

/**
 * Contract statuses in display order. Labels and tones only: which status applies, and which a user
 * may choose (ContractDetail.allowed_statuses), is decided by the backend.
 */
export const CONTRACT_STATUSES: readonly { value: ContractStatus; label: string; tone: Tone }[] = [
  { value: "NEW", label: "New", tone: "blue" },
  { value: "IN_PROGRESS", label: "In-progress", tone: "violet" },
  { value: "ACTIVE", label: "Active", tone: "green" },
  { value: "TERMINATED", label: "Terminated", tone: "red" },
  { value: "EXPIRED", label: "Expired", tone: "slate" },
];

function statusDef(status: ContractStatus) {
  return CONTRACT_STATUSES.find((s) => s.value === status) ?? CONTRACT_STATUSES[0]!;
}

/** Status alone (no duration): the duration is shown by the expiry notification. */
export function statusLabel(c: Pick<ContractListItem, "status">): string {
  return statusDef(c.status).label;
}

export function statusTone(c: Pick<ContractListItem, "status">): Tone {
  return statusDef(c.status).tone;
}

/** The expiry-window notification, shown whenever the backend assigns an expiry bucket. */
export function expiryNotice(
  c: Pick<ContractListItem, "status" | "expiry_status" | "expiry_bucket">,
): { label: string; tone: Tone } | null {
  if (!c.expiry_bucket) return null;
  return { label: `Expires in ${c.expiry_bucket.replace("_", "–")} days`, tone: contractTone(c) };
}
