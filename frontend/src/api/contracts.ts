import { apiRequest } from "./client";
import type {
  ContractDetail,
  ContractListParams,
  ContractListResponse,
  ExpirySummary,
} from "./types";

export function listContracts(
  params: ContractListParams,
  signal?: AbortSignal,
): Promise<ContractListResponse> {
  return apiRequest<ContractListResponse>("/contracts", { params: { ...params }, signal });
}

export function getContract(id: number, signal?: AbortSignal): Promise<ContractDetail> {
  return apiRequest<ContractDetail>(`/contracts/${id}`, { signal });
}

export function getExpirySummary(signal?: AbortSignal): Promise<ExpirySummary> {
  return apiRequest<ExpirySummary>("/contracts/expiry-summary", { signal });
}
