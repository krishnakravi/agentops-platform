const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface RequestOptions extends RequestInit {
  params?: Record<string, string>;
}

function getAuthToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("agentops_token");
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

  private getHeaders(): Record<string, string> {
    const headers: Record<string, string> = {
      "Content-Type": "application/json",
    };
    const token = getAuthToken();
    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }
    return headers;
  }

  async request<T>(path: string, options: RequestOptions = {}): Promise<T> {
    const { params, ...fetchOptions } = options;
    const url = this.buildUrl(path, params);

    const response = await fetch(url, {
      ...fetchOptions,
      headers: {
        ...this.getHeaders(),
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

// --- Domain-specific API methods (matched to actual backend routes) ---

// GET /api/agents → list[AgentSummary]
// GET /api/agents/{agent_type}/actions?page=&page_size= → PaginatedResponse[AgentActionResponse]
// POST /api/agents/{agent_type}/toggle → AgentConfigResponse  body: {enabled}
// PUT /api/agents/{agent_type}/config → AgentConfigResponse  body: {autonomy_level, ...}
// POST /api/agents/run → AgentRunResponse  body: {task_type, payload}
// POST /api/agents/{agent_type}/approve/{action_id} → AgentActionResponse
// POST /api/agents/{agent_type}/reject/{action_id} → AgentActionResponse
export const agentsApi = {
  list: () => api.get("/api/agents"),
  actions: (agentType: string, page = 1, pageSize = 20) =>
    api.get(`/api/agents/${agentType}/actions`, {
      page: String(page),
      page_size: String(pageSize),
    }),
  toggle: (agentType: string, enabled: boolean) =>
    api.post(`/api/agents/${agentType}/toggle`, { enabled }),
  updateConfig: (agentType: string, config: Record<string, unknown>) =>
    api.put(`/api/agents/${agentType}/config`, config),
  run: (taskType = "full_cycle", payload?: Record<string, unknown>) =>
    api.post("/api/agents/run", { task_type: taskType, payload }),
  approve: (agentType: string, actionId: number) =>
    api.post(`/api/agents/${agentType}/approve/${actionId}`),
  reject: (agentType: string, actionId: number) =>
    api.post(`/api/agents/${agentType}/reject/${actionId}`),
};

// GET /api/products?page=&page_size= → PaginatedResponse[ProductResponse]
// GET /api/products/{id} → ProductDetailResponse
// GET /api/products/{id}/price-history → list[PriceHistoryResponse]
export const productsApi = {
  list: (page = 1, pageSize = 20) =>
    api.get("/api/products", {
      page: String(page),
      page_size: String(pageSize),
    }),
  get: (id: number) => api.get(`/api/products/${id}`),
  priceHistory: (id: number) => api.get(`/api/products/${id}/price-history`),
};

// GET /api/inventory → inventory list
// GET /api/inventory/alerts → list[InventoryAlertResponse]
// PUT /api/inventory/{id}/allocate → allocate inventory
export const inventoryApi = {
  list: () => api.get("/api/inventory"),
  alerts: () => api.get("/api/inventory/alerts"),
  allocate: (id: number, quantity: number) =>
    api.request(`/api/inventory/${id}/allocate`, {
      method: "PUT",
      params: { quantity: String(quantity) },
    }),
};

// GET /api/analytics/pnl → list[PnLResponse]
// GET /api/analytics/by-channel → list[ChannelBreakdown]
// GET /api/analytics/agent-roi → list[AgentROIResponse]
// GET /api/analytics/conversion → list[ConversionData]
export const analyticsApi = {
  pnl: () => api.get("/api/analytics/pnl"),
  byChannel: () => api.get("/api/analytics/by-channel"),
  agentRoi: () => api.get("/api/analytics/agent-roi"),
  conversion: () => api.get("/api/analytics/conversion"),
};

// GET /api/dashboard/overview → DashboardOverview
// GET /api/dashboard/kpis → KPIResponse
export const dashboardApi = {
  overview: () => api.get("/api/dashboard/overview"),
  kpis: () => api.get("/api/dashboard/kpis"),
};

// GET /api/settings/integrations → list[IntegrationResponse]
// PUT /api/settings/integrations/{id} → IntegrationResponse
// GET /api/settings/autonomy → AutonomySettingsResponse
// PUT /api/settings/autonomy → AutonomySettingsResponse
export const settingsApi = {
  integrations: () => api.get("/api/settings/integrations"),
  updateIntegration: (id: number, data: Record<string, unknown>) =>
    api.put(`/api/settings/integrations/${id}`, data),
  autonomy: () => api.get("/api/settings/autonomy"),
  updateAutonomy: (data: Record<string, unknown>) =>
    api.put("/api/settings/autonomy", data),
};

// GET /api/orders?page=&page_size= → OrderListResponse
// GET /api/orders/{id} → OrderResponse
// POST /api/orders → OrderResponse
export const ordersApi = {
  list: (page = 1, pageSize = 20) =>
    api.get("/api/orders", {
      page: String(page),
      page_size: String(pageSize),
    }),
  get: (id: number) => api.get(`/api/orders/${id}`),
  create: (data: Record<string, unknown>) => api.post("/api/orders", data),
};

// Auth endpoints
export const authApi = {
  login: (email: string, password: string) =>
    api.post<{ access_token: string; refresh_token: string; token_type: string }>(
      "/api/auth/login",
      { email, password }
    ),
  register: (data: { email: string; password: string; full_name?: string; company_name?: string }) =>
    api.post("/api/auth/register", data),
  me: () => api.get("/api/auth/me"),
  refresh: (refreshToken: string) =>
    api.post("/api/auth/refresh", { refresh_token: refreshToken }),
};
