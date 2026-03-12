"use client";

import React, { useState, useCallback } from "react";
import { Card, CardContent } from "@/components/ui/card";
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
  Package,
  ArrowRight,
  TrendingDown,
  TrendingUp,
  RefreshCw,
  Loader2,
} from "lucide-react";
import { formatNumber } from "@/lib/utils";
import { useApi, useMutation } from "@/lib/hooks";
import { inventoryApi } from "@/lib/api";
import type { InventoryAlert, Channel } from "@/lib/types";

// --- Types ---

interface InventoryProduct {
  id: string;
  name: string;
  sku: string;
  shopify: number;
  amazon: number;
  ebay: number;
  total: number;
  reorderPoint: number;
  status: "healthy" | "low" | "critical" | "overstock";
}

interface BackendInventoryAlert {
  product_id: number;
  product_name: string;
  channel_name: string;
  quantity: number;
  reorder_point: number;
  alert_type: string;
}

interface AllocationRecommendation {
  id: string;
  product: string;
  productId: number;
  from: "Shopify" | "Amazon" | "eBay";
  to: "Shopify" | "Amazon" | "eBay";
  quantity: number;
  reason: string;
  confidence: string;
  estimatedImpact: string;
}

// --- Fallback data for graceful degradation ---

const fallbackInventory: InventoryProduct[] = [
  {
    id: "1",
    name: "Wireless Earbuds Pro",
    sku: "WEP-001",
    shopify: 145,
    amazon: 12,
    ebay: 67,
    total: 224,
    reorderPoint: 50,
    status: "low",
  },
  {
    id: "2",
    name: "Smart Watch Ultra",
    sku: "SWU-002",
    shopify: 89,
    amazon: 23,
    ebay: 34,
    total: 146,
    reorderPoint: 30,
    status: "healthy",
  },
  {
    id: "3",
    name: "USB-C Hub 7-in-1",
    sku: "UCH-003",
    shopify: 340,
    amazon: 178,
    ebay: 95,
    total: 613,
    reorderPoint: 100,
    status: "overstock",
  },
  {
    id: "4",
    name: "Laptop Stand Adjustable",
    sku: "LSA-004",
    shopify: 56,
    amazon: 134,
    ebay: 28,
    total: 218,
    reorderPoint: 40,
    status: "healthy",
  },
  {
    id: "5",
    name: "Mechanical Keyboard RGB",
    sku: "MKR-005",
    shopify: 78,
    amazon: 45,
    ebay: 8,
    total: 131,
    reorderPoint: 35,
    status: "low",
  },
];

const fallbackAlerts: InventoryAlert[] = [
  {
    id: "a1",
    productId: "1",
    productName: "Wireless Earbuds Pro",
    channel: "amazon",
    type: "low_stock",
    currentStock: 12,
    threshold: 25,
    recommendation:
      "Transfer 40 units from Shopify (145 units, 3x needed) or trigger emergency reorder of 100 units (7-day lead time).",
    severity: "critical",
    timestamp: new Date(Date.now() - 360000),
  },
  {
    id: "a2",
    productId: "5",
    productName: "Mechanical Keyboard RGB",
    channel: "ebay",
    type: "low_stock",
    currentStock: 8,
    threshold: 15,
    recommendation:
      "Reallocate 20 units from Shopify channel. eBay demand trending up 18% this week.",
    severity: "warning",
    timestamp: new Date(Date.now() - 1200000),
  },
  {
    id: "a3",
    productId: "3",
    productName: "USB-C Hub 7-in-1",
    channel: "shopify",
    type: "overstock",
    currentStock: 340,
    threshold: 150,
    recommendation:
      "Excess of 190 units. Recommend: 1) Bundle deal with Laptop Stand, 2) Redistribute 80 units to Amazon, 3) Run flash sale at 15% off.",
    severity: "warning",
    timestamp: new Date(Date.now() - 3600000),
  },
  {
    id: "a4",
    productId: "2",
    productName: "Smart Watch Ultra",
    channel: "amazon",
    type: "reorder",
    currentStock: 23,
    threshold: 30,
    recommendation:
      "Approaching reorder point. Current velocity: 4.2 units/day. Recommend ordering 150 units with 12-day lead time.",
    severity: "info",
    timestamp: new Date(Date.now() - 7200000),
  },
];

const fallbackRecommendations: AllocationRecommendation[] = [
  {
    id: "r1",
    product: "Wireless Earbuds Pro",
    productId: 1,
    from: "Shopify",
    to: "Amazon",
    quantity: 40,
    reason:
      "Amazon stock critically low (12 units). Shopify has 145 units — well above threshold.",
    confidence: "High",
    estimatedImpact: "+$2,960 weekly revenue from prevented stockout",
  },
  {
    id: "r2",
    product: "Mechanical Keyboard RGB",
    productId: 5,
    from: "Shopify",
    to: "eBay",
    quantity: 20,
    reason:
      "eBay demand trending up 18%. Only 8 units remaining vs 78 on Shopify.",
    confidence: "Medium",
    estimatedImpact: "+$1,400 weekly revenue from increased eBay availability",
  },
  {
    id: "r3",
    product: "USB-C Hub 7-in-1",
    productId: 3,
    from: "Shopify",
    to: "Amazon",
    quantity: 80,
    reason:
      "Shopify overstocked at 340 units. Amazon can absorb 80 units based on current sell-through rate.",
    confidence: "High",
    estimatedImpact: "Reduce carrying cost by $420/month",
  },
];

// --- Helpers ---

function mapBackendAlert(alert: BackendInventoryAlert, index: number): InventoryAlert {
  const alertType = alert.alert_type as InventoryAlert["type"];
  const channelName = alert.channel_name.toLowerCase() as Channel;
  const isLow = alert.quantity < alert.reorder_point;

  let severity: InventoryAlert["severity"] = "info";
  if (alertType === "low_stock") {
    severity = alert.quantity < alert.reorder_point * 0.5 ? "critical" : "warning";
  } else if (alertType === "overstock") {
    severity = "warning";
  }

  let recommendation = "";
  if (alertType === "low_stock") {
    recommendation = `Stock is low at ${alert.quantity} units (reorder point: ${alert.reorder_point}). Consider reallocating from another channel or placing a reorder.`;
  } else if (alertType === "overstock") {
    recommendation = `Stock is ${alert.quantity} units, well above reorder point of ${alert.reorder_point}. Consider redistributing to other channels.`;
  } else {
    recommendation = `Approaching reorder point. Current: ${alert.quantity}, threshold: ${alert.reorder_point}.`;
  }

  return {
    id: `api-${alert.product_id}-${channelName}-${index}`,
    productId: String(alert.product_id),
    productName: alert.product_name,
    channel: channelName,
    type: alertType || (isLow ? "low_stock" : "reorder"),
    currentStock: alert.quantity,
    threshold: alert.reorder_point,
    recommendation,
    severity,
    timestamp: new Date(),
  };
}

function StockCell({
  value,
  threshold,
  total,
}: {
  value: number;
  threshold: number;
  total: number;
}) {
  const ratio = value / threshold;
  let color = "text-foreground";
  if (ratio < 0.5) {
    color = "text-red-400";
  } else if (ratio < 1) {
    color = "text-amber-400";
  }

  return (
    <div className="text-right">
      <span className={`font-medium ${color}`}>{formatNumber(value)}</span>
    </div>
  );
}

function statusBadgeVariant(
  status: InventoryProduct["status"]
): "active" | "warning" | "error" | "info" {
  switch (status) {
    case "healthy":
      return "active";
    case "low":
      return "warning";
    case "critical":
      return "error";
    case "overstock":
      return "info";
    default:
      return "info";
  }
}

// --- Main Component ---

export default function InventoryPage() {
  const [tab, setTab] = useState("grid");
  const [dismissedRecs, setDismissedRecs] = useState<Set<string>>(new Set());

  // API data fetching with fallback
  const {
    data: inventoryData,
    loading: invLoading,
    error: invError,
    refetch: refetchInventory,
  } = useApi<InventoryProduct[]>("/api/inventory", fallbackInventory);

  const {
    data: rawAlerts,
    loading: alertsLoading,
    refetch: refetchAlerts,
  } = useApi<BackendInventoryAlert[]>("/api/inventory/alerts", []);

  // Mutation for allocating inventory
  const { mutate: allocate, loading: allocating } = useMutation(
    (id: number, quantity: number) => inventoryApi.allocate(id, quantity)
  );

  // Map backend alerts to frontend shape, falling back if API returned empty
  const alertsData: InventoryAlert[] =
    rawAlerts && rawAlerts.length > 0
      ? rawAlerts.map(mapBackendAlert)
      : fallbackAlerts;

  const inventory = inventoryData || fallbackInventory;
  const recommendations = fallbackRecommendations;

  const visibleRecommendations = recommendations.filter(
    (rec) => !dismissedRecs.has(rec.id)
  );

  const handleSyncAll = useCallback(() => {
    refetchInventory();
    refetchAlerts();
  }, [refetchInventory, refetchAlerts]);

  const handleAcceptRecommendation = useCallback(
    async (rec: AllocationRecommendation) => {
      // NOTE: rec.productId is used as the inventory record ID for now.
      // When real recommendations come from the API, they should include inventory_id.
      const result = await allocate(rec.productId, rec.quantity);
      if (result !== null) {
        setDismissedRecs((prev) => new Set(prev).add(rec.id));
        refetchInventory();
        refetchAlerts();
      }
    },
    [allocate, refetchInventory, refetchAlerts]
  );

  const handleDismissRecommendation = useCallback((recId: string) => {
    setDismissedRecs((prev) => new Set(prev).add(recId));
  }, []);

  const isLoading = invLoading || alertsLoading;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-foreground">Inventory</h1>
          <p className="text-sm text-muted-foreground mt-1">
            Multi-channel inventory management with AI-powered recommendations
          </p>
        </div>
        <Button
          variant="outline"
          size="sm"
          onClick={handleSyncAll}
          disabled={isLoading}
        >
          {isLoading ? (
            <Loader2 className="h-4 w-4 mr-2 animate-spin" />
          ) : (
            <RefreshCw className="h-4 w-4 mr-2" />
          )}
          Sync All Channels
        </Button>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-muted-foreground">Total SKUs</p>
            <p className="text-2xl font-bold text-foreground mt-1">
              {inventory.length}
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-muted-foreground">Total Units</p>
            <p className="text-2xl font-bold text-foreground mt-1">
              {formatNumber(inventory.reduce((s, p) => s + p.total, 0))}
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-muted-foreground">Low Stock Alerts</p>
            <p className="text-2xl font-bold text-amber-400 mt-1">
              {alertsData.filter((a) => a.type === "low_stock").length}
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-muted-foreground">Overstock Items</p>
            <p className="text-2xl font-bold text-blue-400 mt-1">
              {inventory.filter((p) => p.status === "overstock").length}
            </p>
          </CardContent>
        </Card>
      </div>

      <Tabs value={tab} onValueChange={setTab}>
        <TabsList>
          <TabsTrigger value="grid">Inventory Grid</TabsTrigger>
          <TabsTrigger value="alerts">
            Stock Alerts
            <Badge variant="warning" className="ml-2 text-[10px] px-1.5 py-0">
              {alertsData.length}
            </Badge>
          </TabsTrigger>
          <TabsTrigger value="recommendations">Recommendations</TabsTrigger>
        </TabsList>

        <TabsContent value="grid">
          <Card>
            <CardContent className="p-0">
              {invLoading ? (
                <div className="flex items-center justify-center py-12">
                  <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
                  <span className="ml-2 text-sm text-muted-foreground">
                    Loading inventory...
                  </span>
                </div>
              ) : (
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Product</TableHead>
                      <TableHead>SKU</TableHead>
                      <TableHead className="text-right">Shopify</TableHead>
                      <TableHead className="text-right">Amazon</TableHead>
                      <TableHead className="text-right">eBay</TableHead>
                      <TableHead className="text-right">Total</TableHead>
                      <TableHead className="text-right">
                        Reorder Point
                      </TableHead>
                      <TableHead>Status</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {inventory.map((product) => (
                      <TableRow key={product.id}>
                        <TableCell className="font-medium">
                          {product.name}
                        </TableCell>
                        <TableCell className="text-xs text-muted-foreground">
                          {product.sku}
                        </TableCell>
                        <TableCell>
                          <StockCell
                            value={product.shopify}
                            threshold={product.reorderPoint}
                            total={product.total}
                          />
                        </TableCell>
                        <TableCell>
                          <StockCell
                            value={product.amazon}
                            threshold={product.reorderPoint}
                            total={product.total}
                          />
                        </TableCell>
                        <TableCell>
                          <StockCell
                            value={product.ebay}
                            threshold={product.reorderPoint}
                            total={product.total}
                          />
                        </TableCell>
                        <TableCell className="text-right font-bold">
                          {formatNumber(product.total)}
                        </TableCell>
                        <TableCell className="text-right text-muted-foreground">
                          {formatNumber(product.reorderPoint)}
                        </TableCell>
                        <TableCell>
                          <Badge variant={statusBadgeVariant(product.status)}>
                            {product.status}
                          </Badge>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="alerts">
          <div className="space-y-4">
            {alertsLoading ? (
              <div className="flex items-center justify-center py-12">
                <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
                <span className="ml-2 text-sm text-muted-foreground">
                  Loading alerts...
                </span>
              </div>
            ) : (
              alertsData.map((alert) => (
                <Card key={alert.id}>
                  <CardContent className="p-5">
                    <div className="flex items-start gap-3">
                      <div
                        className={`mt-0.5 flex h-8 w-8 items-center justify-center rounded-lg ${
                          alert.severity === "critical"
                            ? "bg-red-400/10 text-red-400"
                            : alert.severity === "warning"
                            ? "bg-amber-400/10 text-amber-400"
                            : "bg-blue-400/10 text-blue-400"
                        }`}
                      >
                        {alert.type === "overstock" ? (
                          <TrendingUp className="h-4 w-4" />
                        ) : alert.type === "low_stock" ? (
                          <TrendingDown className="h-4 w-4" />
                        ) : (
                          <Package className="h-4 w-4" />
                        )}
                      </div>
                      <div className="flex-1">
                        <div className="flex items-center gap-2">
                          <h3 className="text-sm font-semibold text-foreground">
                            {alert.productName}
                          </h3>
                          <Badge
                            variant={
                              alert.severity as "critical" | "warning" | "info"
                            }
                          >
                            {alert.type.replace("_", " ")}
                          </Badge>
                          <Badge
                            variant="secondary"
                            className="text-[10px] capitalize"
                          >
                            {alert.channel}
                          </Badge>
                        </div>
                        <p className="text-sm text-muted-foreground mt-1">
                          Current stock:{" "}
                          <span className="font-medium text-foreground">
                            {alert.currentStock}
                          </span>
                          {" / "}
                          Threshold:{" "}
                          <span className="font-medium text-foreground">
                            {alert.threshold}
                          </span>
                        </p>
                        <div className="mt-2 rounded-lg bg-muted/30 p-3 border border-border/50">
                          <p className="text-xs font-medium text-foreground mb-1">
                            Agent Recommendation:
                          </p>
                          <p className="text-xs text-muted-foreground leading-relaxed">
                            {alert.recommendation}
                          </p>
                        </div>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              ))
            )}
          </div>
        </TabsContent>

        <TabsContent value="recommendations">
          <div className="space-y-4">
            {visibleRecommendations.length === 0 ? (
              <Card>
                <CardContent className="p-8 text-center">
                  <p className="text-sm text-muted-foreground">
                    All recommendations have been addressed.
                  </p>
                </CardContent>
              </Card>
            ) : (
              visibleRecommendations.map((rec) => (
                <Card key={rec.id}>
                  <CardContent className="p-5">
                    <div className="flex items-center justify-between">
                      <div className="flex-1">
                        <h3 className="text-sm font-semibold text-foreground">
                          {rec.product}
                        </h3>
                        <div className="flex items-center gap-2 mt-2">
                          <Badge variant="secondary">{rec.from}</Badge>
                          <ArrowRight className="h-4 w-4 text-muted-foreground" />
                          <Badge variant="secondary">{rec.to}</Badge>
                          <span className="text-sm font-bold text-foreground ml-2">
                            {rec.quantity} units
                          </span>
                        </div>
                        <p className="text-sm text-muted-foreground mt-2">
                          {rec.reason}
                        </p>
                        <div className="flex items-center gap-4 mt-2">
                          <span className="text-xs text-emerald-400 font-medium">
                            {rec.estimatedImpact}
                          </span>
                          <Badge
                            variant={
                              rec.confidence === "High" ? "active" : "idle"
                            }
                            className="text-[10px]"
                          >
                            {rec.confidence} Confidence
                          </Badge>
                        </div>
                      </div>
                      <div className="flex gap-2 ml-4">
                        <Button
                          size="sm"
                          disabled={allocating}
                          onClick={() => handleAcceptRecommendation(rec)}
                        >
                          {allocating ? "Allocating..." : "Accept"}
                        </Button>
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => handleDismissRecommendation(rec.id)}
                        >
                          Dismiss
                        </Button>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              ))
            )}
          </div>
        </TabsContent>
      </Tabs>
    </div>
  );
}
