"use client";

import { useState, useEffect, useCallback } from "react";
import { api } from "./api";

interface UseApiResult<T> {
  data: T | null;
  loading: boolean;
  error: string | null;
  refetch: () => void;
}

/**
 * Generic data fetching hook with fallback to default data.
 * When the API is unreachable (e.g., demo mode), returns fallbackData.
 */
export function useApi<T>(
  path: string,
  fallbackData: T,
  params?: Record<string, string>
): UseApiResult<T> {
  const [data, setData] = useState<T | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await api.get<T>(path, params);
      setData(result);
    } catch (err) {
      // Fallback to mock data when API is unavailable
      setData(fallbackData);
      setError(err instanceof Error ? err.message : "API unavailable");
    } finally {
      setLoading(false);
    }
  }, [path]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  return { data, loading, error, refetch: fetchData };
}

/**
 * Returns stored auth token or null.
 */
export function getAuthToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("agentops_token");
}

/**
 * Returns auth headers for API calls.
 */
export function getAuthHeaders(): Record<string, string> {
  const token = getAuthToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}
