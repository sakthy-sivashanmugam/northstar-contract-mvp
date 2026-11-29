import { apiRequest } from "./client";
import type {
  ContractDetail,
  ContractCreate,
  ContractListItem,
  ContractListParams,
  ContractStatus,
  ContractListResponse,
  ExpirySummary,
} from "./types";

export function listContracts(
  params: ContractListParams,
  signal?: AbortSignal,
): Promise<ContractListResponse> {
  return apiRequest<ContractListResponse>("/contracts", { params: { ...params }, signal });
}

/** The API's largest allowed page_size. */
const MAX_PAGE_SIZE = 100;

/**
 * Every contract matching the filters, gathered from as many API pages as needed.
 * The workspace pages through this list in the browser.
 */
export async function listAllContracts(
  params: Omit<ContractListParams, "page" | "page_size">,
  signal?: AbortSignal,
): Promise<ContractListItem[]> {
  const items: ContractListItem[] = [];
  for (let page = 1; ; page += 1) {
    const batch = await listContracts({ ...params, page, page_size: MAX_PAGE_SIZE }, signal);
    items.push(...batch.items);
    if (batch.items.length === 0 || items.length >= batch.total) return items;
  }
}

export function createContract(data: ContractCreate): Promise<ContractDetail> {
  return apiRequest<ContractDetail>("/contracts", { method: "POST", body: data });
}

export function getContract(id: number, signal?: AbortSignal): Promise<ContractDetail> {
  return apiRequest<ContractDetail>(`/contracts/${id}`, { signal });
}

/** Expired is accepted only once the end date has passed (it restores the automatic status). */
export function updateContractStatus(id: number, status: ContractStatus): Promise<ContractDetail> {
  return apiRequest<ContractDetail>(`/contracts/${id}/status`, { method: "PATCH", body: { status } });
}

export function getExpirySummary(signal?: AbortSignal): Promise<ExpirySummary> {
  return apiRequest<ExpirySummary>("/contracts/expiry-summary", { signal });
}
