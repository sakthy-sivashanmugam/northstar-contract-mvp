// TypeScript mirrors of the backend response schemas (backend/app/schemas).

export type ExpiryStatus = "ACTIVE" | "EXPIRING_SOON" | "EXPIRED";
/**
 * User-facing status: New / In-progress / Active / Terminated are set by users;
 * Expired comes from the end date (a Terminated contract stays Terminated).
 */
export type ContractStatus = "NEW" | "IN_PROGRESS" | "ACTIVE" | "TERMINATED" | "EXPIRED";
export type ExpiryBucket = "0_30" | "31_60" | "61_90";
export type UserRole = "PROCUREMENT_USER" | "BUSINESS_OWNER";
export type RenewalType = "AUTO_RENEWAL" | "MANUAL_RENEWAL" | "NO_RENEWAL";
export type AlertStatus = "PENDING" | "SENT" | "FAILED";

export interface AuthenticatedUser {
  id: number;
  email: string;
  full_name: string;
  role: UserRole;
}

export interface TokenResponse {
  access_token: string;
  token_type: "bearer";
  expires_in: number;
  user: AuthenticatedUser;
}

export interface SupplierRef {
  id: number;
  name: string;
}

export interface UserRef {
  id: number;
  full_name: string;
  email: string;
}

export interface ContractListItem {
  id: number;
  contract_id: string;
  title: string;
  category: string;
  supplier: SupplierRef;
  start_date: string;
  end_date: string;
  days_remaining: number;
  status: ContractStatus;
  expiry_status: ExpiryStatus;
  expiry_bucket: ExpiryBucket | null;
  procurement_owner: UserRef | null;
  has_notice_period_warning: boolean;
}

export interface ContractListResponse {
  items: ContractListItem[];
  total: number;
  page: number;
  page_size: number;
}

export interface AlertHistoryItem {
  id: number;
  alert_type: "EXPIRY_90_DAY";
  status: AlertStatus;
  recipient_email: string;
  used_fallback: boolean;
  sent_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface ContractDetail extends ContractListItem {
  business_owner: UserRef | null;
  contract_value: string | null; // decimal serialised as a string; never parse to float
  currency: string;
  renewal_type: RenewalType;
  notice_period_days: number;
  notice_period_warning: string | null;
  /** Statuses the user may choose today (Expired only once the end date has passed). */
  allowed_statuses: ContractStatus[];
  alert_history: AlertHistoryItem[];
  created_at: string;
  updated_at: string;
}

export interface ExpirySummary {
  expiring_0_30: number;
  expiring_31_60: number;
  expiring_61_90: number;
  expired: number;
  active: number;
  total: number;
  as_of: string;
}

export interface OwnerOption {
  id: number;
  full_name: string;
}

export interface LookupsResponse {
  categories: string[];
  procurement_owners: OwnerOption[];
  procurement_owner_options: OwnerOption[];
  business_owner_options: OwnerOption[];
  suppliers: SupplierOption[];
}

export interface SupplierOption {
  id: number;
  name: string;
}

export interface ContractListParams {
  page?: number;
  page_size?: number;
  search?: string;
  status?: ExpiryStatus;
  bucket?: ExpiryBucket;
  contract_status?: ContractStatus;
  category?: string;
  procurement_owner_id?: number;
  end_date_from?: string;
  end_date_to?: string;
}

export interface ContractCreate {
  title: string;
  category: string;
  supplier_id: number;
  start_date: string;
  end_date: string;
  currency: string;
  renewal_type?: RenewalType;
  notice_period_days: number;
  procurement_owner_id: number | null;
  business_owner_id: number | null;
  contract_value: string | null;
}
