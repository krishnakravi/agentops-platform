const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface RequestOptions extends RequestInit {
  params?: Record<string, string>;
}

class APIClient {
  private baseUrl: string;

  constructor(baseUrl: string) {
    this.baseUrl = baseUrl;
  }

  private buildUrl(path: string, params?: Record<string, string>): string {
    const url = new URL(`${this.baseUrl}${path}`);
    if (params) {
      Object.entries(params).forEach(([key, value]) => {
        url.searchParams.set(key, value);
      });
    }
    return url.toString();
  }

  async request<T>(path: string, options: RequestOptions = {}): Promise<T> {
    const { params, ...fetchOptions } = options;
    const url = this.buildUrl(path, params);

    const response = await fetch(url, {
      ...fetchOptions,
      headers: {
        "Content-Type": "application/json",
        ...fetchOptions.headers,
      },
    });

    if (!response.ok) {
      throw new Error(`API Error: ${response.status} ${response.statusText}`);
    }

    return response.json();
  }

  async get<T>(path: string, params?: Record<string, string>): Promise<T> {
    return this.request<T>(path, { method: "GET", params });
  }

  async post<T>(path: string, body?: unknown): Promise<T> {
    return this.request<T>(path, {
      method: "POST",
      body: body ? JSON.stringify(body) : undefined,
    });
  }

  async put<T>(path: string, body?: unknown): Promise<T> {
    return this.request<T>(path, {
      method: "PUT",
      body: body ? JSON.stringify(body) : undefined,
    });
  }

  async patch<T>(path: string, body?: unknown): Promise<T> {
    return this.request<T>(path, {
      method: "PATCH",
      body: body ? JSON.stringify(body) : undefined,
    });
  }

  async delete<T>(path: string): Promise<T> {
    return this.request<T>(path, { method: "DELETE" });
  }
}

export const api = new APIClient(API_BASE_URL);

// Domain-specific API methods
export const agentsApi = {
  list: () => api.get("/api/agents"),
  get: (id: string) => api.get(`/api/agents/${id}`),
  toggle: (id: string, enabled: boolean) =>
    api.patch(`/api/agents/${id}`, { enabled }),
  setAutonomy: (id: string, level: string) =>
    api.patch(`/api/agents/${id}/autonomy`, { level }),
};

export const productsApi = {
  list: () => api.get("/api/products"),
  get: (id: string) => api.get(`/api/products/${id}`),
  priceHistory: (id: string) => api.get(`/api/products/${id}/price-history`),
};

export const priceChangesApi = {
  list: () => api.get("/api/price-changes"),
  approve: (id: string) => api.post(`/api/price-changes/${id}/approve`),
  reject: (id: string) => api.post(`/api/price-changes/${id}/reject`),
};

export const inventoryApi = {
  list: () => api.get("/api/inventory"),
  alerts: () => api.get("/api/inventory/alerts"),
};

export const analyticsApi = {
  summary: () => api.get("/api/analytics/summary"),
  revenue: (period: string) => api.get("/api/analytics/revenue", { period }),
};

export const settingsApi = {
  integrations: () => api.get("/api/settings/integrations"),
  notifications: () => api.get("/api/settings/notifications"),
  apiKeys: () => api.get("/api/settings/api-keys"),
};
