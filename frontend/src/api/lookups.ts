import { apiRequest } from "./client";
import type { LookupsResponse } from "./types";

export function getLookups(signal?: AbortSignal): Promise<LookupsResponse> {
  return apiRequest<LookupsResponse>("/lookups", { signal });
}
