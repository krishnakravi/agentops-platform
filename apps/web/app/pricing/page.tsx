"use client";

import React, { useState, useCallback, useEffect } from "react";
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs";
import {
  Table,
  TableHeader,
  TableBody,
  TableHead,
  TableRow,
  TableCell,
} from "@/components/ui/table";
import {
  CheckCircle,
  XCircle,
  TrendingUp,
  TrendingDown,
  History,
} from "lucide-react";
import { formatCurrency, timeAgo } from "@/lib/utils";
import { useApi } from "@/lib/hooks";
import { productsApi, agentsApi } from "@/lib/api";

// --- Types matching backend schemas ---

interface ProductResponse {
  id: number;
  merchant_id: number;
  name: string;
  sku: string;
  description: string | null;
  base_cost: number;
  current_price: number;
  category: string;
  image_url: string | null;
  created_at: string;
}

interface PaginatedProducts {
  items: ProductResponse[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

interface AgentAction {
  id: number;
  merchant_id: number;
  agent_type: string;
  action_type: string;
  description: string;
  risk_level: string;
  status: string;
  metadata_json: string | null;
  created_at: string;
}

interface PaginatedActions {
  items: AgentAction[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

interface PriceHistoryEntry {
  id: number;
  product_id: number;
  channel_id: number;
  channel_name: string | null;
  old_price: number;
  new_price: number;
  reason: string;
  decided_by: string;
  created_at: string;
}

// --- Fallback data ---

const fallbackProducts: PaginatedProducts = {
  items: [
    { id: 1, merchant_id: 1, name: "Wireless Earbuds Pro", sku: "WEP-001", description: null, base_cost: 32.0, current_price: 74.99, category: "Audio", image_url: null, created_at: "" },
    { id: 2, merchant_id: 1, name: "Smart Watch Ultra", sku: "SWU-002", description: null, base_cost: 145.0, current_price: 299.99, category: "Wearables", image_url: null, created_at: "" },
    { id: 3, merchant_id: 1, name: "USB-C Hub 7-in-1", sku: "UCH-003", description: null, base_cost: 12.5, current_price: 34.99, category: "Accessories", image_url: null, created_at: "" },
  ],
  total: 3, page: 1, page_size: 20, total_pages: 1,
};

const fallbackActions: PaginatedActions = {
  items: [],
  total: 0, page: 1, page_size: 50, total_pages: 0,
};

// --- Chart tooltip ---

function PriceHistoryTooltip({ active, payload, label }: {
  active?: boolean;
  payload?: Array<{ value: number; name: string; color: string }>;
  label?: string;
}) {
  if (!active || !payload) return null;
  return (
    <div className="rounded-lg border border-border bg-card p-3 shadow-lg">
      <p className="text-sm font-medium text-foreground mb-1">{label}</p>
      {payload.map((entry) => (
        <div key={entry.name} className="flex items-center justify-between gap-4 text-xs">
          <span className="text-muted-foreground capitalize">{entry.name}</span>
          <span className="font-medium text-foreground">{formatCurrency(entry.value)}</span>
        </div>
      ))}
    </div>
  );
}

export default function PricingPage() {
  const [tab, setTab] = useState("products");
  const { data: productsData, refetch: refetchProducts } = useApi<PaginatedProducts>(
    "/api/products", fallbackProducts
  );
  const { data: actionsData, refetch: refetchActions } = useApi<PaginatedActions>(
    "/api/agents/pricing/actions", fallbackActions, { page: "1", page_size: "50" }
  );
  const [selectedProductId, setSelectedProductId] = useState<number | null>(null);
  const [priceHistory, setPriceHistory] = useState<PriceHistoryEntry[]>([]);
  const [loadingHistory, setLoadingHistory] = useState(false);

  const products = productsData?.items || fallbackProducts.items;
  const actions = actionsData?.items || [];
  const pendingCount = actions.filter((a) => a.status === "proposed").length;

  // Load price history when a product is selected
  const loadPriceHistory = useCallback(async (productId: number) => {
    setSelectedProductId(productId);
    setLoadingHistory(true);
    try {
      const history = await productsApi.priceHistory(productId) as PriceHistoryEntry[];
      setPriceHistory(history);
    } catch {
      setPriceHistory([]);
    } finally {
      setLoadingHistory(false);
    }
  }, []);

  // Auto-select first product for history tab
  useEffect(() => {
    if (products.length > 0 && selectedProductId === null) {
      loadPriceHistory(products[0].id);
    }
  }, [products, selectedProductId, loadPriceHistory]);

  const handleApprove = useCallback(async (actionId: number) => {
    try {
      await agentsApi.approve("pricing", actionId);
      refetchActions();
      refetchProducts();
    } catch {
      // Silently fail — UI shows stale state
    }
  }, [refetchActions, refetchProducts]);

  const handleReject = useCallback(async (actionId: number) => {
    try {
      await agentsApi.reject("pricing", actionId);
      refetchActions();
    } catch {
      // Silently fail
    }
  }, [refetchActions]);

  // Transform price history entries to chart data points
  const chartData = priceHistory.map((entry) => ({
    date: new Date(entry.created_at).toLocaleDateString("en-US", { month: "short", day: "numeric" }),
    oldPrice: entry.old_price,
    newPrice: entry.new_price,
  }));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-foreground">Pricing</h1>
        <p className="text-sm text-muted-foreground mt-1">
          Monitor and approve AI-driven pricing decisions across all products
        </p>
      </div>

      <Tabs value={tab} onValueChange={setTab}>
        <TabsList>
          <TabsTrigger value="products">Product Prices</TabsTrigger>
          <TabsTrigger value="queue">
            Approval Queue
            {pendingCount > 0 && (
              <Badge variant="destructive" className="ml-2 text-[10px] px-1.5 py-0">
                {pendingCount}
              </Badge>
            )}
          </TabsTrigger>
          <TabsTrigger value="history">Price History</TabsTrigger>
        </TabsList>

        {/* --- Product Prices Tab --- */}
        <TabsContent value="products">
          <Card>
            <CardContent className="p-0">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Product</TableHead>
                    <TableHead>SKU</TableHead>
                    <TableHead>Category</TableHead>
                    <TableHead className="text-right">Current Price</TableHead>
                    <TableHead className="text-right">Cost</TableHead>
                    <TableHead className="text-right">Margin</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {products.map((product) => {
                    const margin = product.current_price > 0
                      ? ((product.current_price - product.base_cost) / product.current_price) * 100
                      : 0;

                    return (
                      <TableRow key={product.id}>
                        <TableCell className="font-medium">{product.name}</TableCell>
                        <TableCell className="text-muted-foreground text-xs">{product.sku}</TableCell>
                        <TableCell className="text-muted-foreground text-xs capitalize">{product.category}</TableCell>
                        <TableCell className="text-right font-medium">
                          {formatCurrency(product.current_price)}
                        </TableCell>
                        <TableCell className="text-right text-muted-foreground">
                          {formatCurrency(product.base_cost)}
                        </TableCell>
                        <TableCell className="text-right">
                          <Badge variant={margin > 55 ? "active" : margin > 40 ? "idle" : "error"}>
                            {margin.toFixed(1)}%
                          </Badge>
                        </TableCell>
                      </TableRow>
                    );
                  })}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </TabsContent>

        {/* --- Approval Queue Tab --- */}
        <TabsContent value="queue">
          <div className="space-y-4">
            {actions.length === 0 ? (
              <Card>
                <CardContent className="p-8 text-center">
                  <p className="text-sm text-muted-foreground">
                    No pricing actions recorded yet. Run the pricing agent to generate recommendations.
                  </p>
                </CardContent>
              </Card>
            ) : (
              actions.map((action) => {
                let metadata: Record<string, unknown> = {};
                try {
                  if (action.metadata_json) metadata = JSON.parse(action.metadata_json);
                } catch { /* ignore parse errors */ }

                const oldPrice = metadata.old_price as number | undefined;
                const newPrice = metadata.new_price as number | undefined;

                return (
                  <Card key={action.id}>
                    <CardContent className="p-5">
                      <div className="flex items-start justify-between">
                        <div className="flex-1">
                          <div className="flex items-center gap-3">
                            <Badge variant="secondary" className="text-[10px]">
                              {action.action_type}
                            </Badge>
                            <Badge
                              variant={
                                action.status === "proposed"
                                  ? "warning"
                                  : action.status === "approved" || action.status === "executed"
                                  ? "active"
                                  : "error"
                              }
                            >
                              {action.status}
                            </Badge>
                            <Badge
                              variant="secondary"
                              className={`text-[10px] ${
                                action.risk_level === "low"
                                  ? "bg-emerald-500/10 text-emerald-400"
                                  : action.risk_level === "medium"
                                  ? "bg-amber-500/10 text-amber-400"
                                  : "bg-red-500/10 text-red-400"
                              }`}
                            >
                              {action.risk_level}
                            </Badge>
                          </div>
                          {oldPrice != null && newPrice != null && (
                            <div className="flex items-center gap-2 mt-2">
                              <span className="text-lg font-bold text-muted-foreground line-through">
                                {formatCurrency(oldPrice)}
                              </span>
                              <span className="text-lg font-bold text-foreground">
                                {formatCurrency(newPrice)}
                              </span>
                              <span
                                className={`text-sm font-medium flex items-center gap-1 ${
                                  newPrice < oldPrice ? "text-red-400" : "text-emerald-400"
                                }`}
                              >
                                {newPrice < oldPrice ? (
                                  <TrendingDown className="h-3 w-3" />
                                ) : (
                                  <TrendingUp className="h-3 w-3" />
                                )}
                                ({(((newPrice - oldPrice) / oldPrice) * 100).toFixed(1)}%)
                              </span>
                            </div>
                          )}
                          <p className="text-sm text-muted-foreground mt-2">
                            {action.description}
                          </p>
                          <p className="text-[10px] text-muted-foreground mt-1">
                            {timeAgo(new Date(action.created_at))}
                          </p>
                        </div>
                        {action.status === "proposed" && (
                          <div className="flex gap-2 ml-4">
                            <Button size="sm" onClick={() => handleApprove(action.id)}>
                              <CheckCircle className="h-4 w-4 mr-1" />
                              Approve
                            </Button>
                            <Button size="sm" variant="outline" onClick={() => handleReject(action.id)}>
                              <XCircle className="h-4 w-4 mr-1" />
                              Reject
                            </Button>
                          </div>
                        )}
                      </div>
                    </CardContent>
                  </Card>
                );
              })
            )}
          </div>
        </TabsContent>

        {/* --- Price History Tab --- */}
        <TabsContent value="history">
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle className="flex items-center gap-2">
                  <History className="h-4 w-4" />
                  Price History — {products.find((p) => p.id === selectedProductId)?.name || "Select a product"}
                </CardTitle>
                <div className="flex gap-2 flex-wrap">
                  {products.slice(0, 5).map((p) => (
                    <Button
                      key={p.id}
                      variant={selectedProductId === p.id ? "default" : "outline"}
                      size="sm"
                      className="text-xs"
                      onClick={() => loadPriceHistory(p.id)}
                    >
                      {p.name.split(" ").slice(0, 2).join(" ")}
                    </Button>
                  ))}
                </div>
              </div>
            </CardHeader>
            <CardContent>
              {loadingHistory ? (
                <p className="text-sm text-muted-foreground text-center py-12">Loading price history...</p>
              ) : chartData.length === 0 ? (
                <p className="text-sm text-muted-foreground text-center py-12">
                  No price history available for this product.
                </p>
              ) : (
                <div className="h-[300px] w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={chartData}>
                      <defs>
                        <linearGradient id="priceGrad" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="#34d399" stopOpacity={0.3} />
                          <stop offset="95%" stopColor="#34d399" stopOpacity={0} />
                        </linearGradient>
                        <linearGradient id="oldGrad" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="#f87171" stopOpacity={0.2} />
                          <stop offset="95%" stopColor="#f87171" stopOpacity={0} />
                        </linearGradient>
                      </defs>
                      <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                      <XAxis dataKey="date" stroke="#64748b" fontSize={11} tickLine={false} axisLine={false} />
                      <YAxis
                        stroke="#64748b"
                        fontSize={11}
                        tickLine={false}
                        axisLine={false}
                        tickFormatter={(v) => `$${v}`}
                        domain={["dataMin - 5", "dataMax + 5"]}
                      />
                      <Tooltip content={<PriceHistoryTooltip />} />
                      <Area
                        type="monotone"
                        dataKey="newPrice"
                        stroke="#34d399"
                        fill="url(#priceGrad)"
                        strokeWidth={2}
                        name="New Price"
                      />
                      <Area
                        type="monotone"
                        dataKey="oldPrice"
                        stroke="#f87171"
                        fill="url(#oldGrad)"
                        strokeWidth={2}
                        strokeDasharray="5 5"
                        name="Old Price"
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}
