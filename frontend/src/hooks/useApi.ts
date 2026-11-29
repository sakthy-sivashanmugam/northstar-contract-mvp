import { useCallback, useEffect, useState } from "react";

import { ApiError } from "../api/client";

export interface ApiState<T> {
  data: T | null;
  /** The key `data` was fetched for; differs from the current key while a new request loads. */
  dataKey: string | null;
  error: ApiError | null;
  loading: boolean;
  reload: () => void;
}

/**
 * Run `fetcher` whenever `key` changes, cancelling the previous request.
 * Previous data stays visible while a new request loads, so tables don't flash.
 * Pass key = null to skip fetching.
 */
export function useApi<T>(fetcher: (signal: AbortSignal) => Promise<T>, key: string | null): ApiState<T> {
  const [data, setData] = useState<T | null>(null);
  const [dataKey, setDataKey] = useState<string | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [loading, setLoading] = useState(key !== null);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    if (key === null) {
      setLoading(false);
      return;
    }
    const controller = new AbortController();
    setLoading(true);
    setError(null);
    fetcher(controller.signal)
      .then((result) => {
        if (controller.signal.aborted) return;
        setData(result);
        setDataKey(key);
      })
      .catch((err: unknown) => {
        if (controller.signal.aborted) return;
        setError(err instanceof ApiError ? err : new ApiError(0, "Something went wrong."));
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
    // `fetcher` is intentionally excluded: `key` captures everything it depends on.
  }, [key, attempt]);

  const reload = useCallback(() => setAttempt((n) => n + 1), []);
  return { data, dataKey, error, loading, reload };
}
