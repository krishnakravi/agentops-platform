"use client";

import React, { useState } from "react";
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
  DollarSign,
} from "lucide-react";
import { formatCurrency } from "@/lib/utils";
import type { PriceChange } from "@/lib/types";

interface Product {
  id: string;
  name: string;
  sku: string;
  currentPrice: number;
  suggestedPrice: number | null;
  competitorPrices: { competitor: string; price: number }[];
  cost: number;
  margin: number;
}

const products: Product[] = [
  {
    id: "1",
    name: "Wireless Earbuds Pro",
    sku: "WEP-001",
    currentPrice: 74.99,
    suggestedPrice: 71.99,
    competitorPrices: [
      { competitor: "CompetitorA", price: 72.99 },
      { competitor: "CompetitorB", price: 69.99 },
      { competitor: "CompetitorC", price: 79.99 },
    ],
    cost: 32.0,
    margin: 57.3,
  },
  {
    id: "2",
    name: "Smart Watch Ultra",
    sku: "SWU-002",
    currentPrice: 299.99,
    suggestedPrice: null,
    competitorPrices: [
      { competitor: "CompetitorA", price: 289.99 },
      { competitor: "CompetitorB", price: 309.99 },
      { competitor: "CompetitorC", price: 294.99 },
    ],
    cost: 145.0,
    margin: 51.7,
  },
  {
    id: "3",
    name: "USB-C Hub 7-in-1",
    sku: "UCH-003",
    currentPrice: 34.99,
    suggestedPrice: 29.99,
    competitorPrices: [
      { competitor: "CompetitorA", price: 24.99 },
      { competitor: "CompetitorB", price: 31.99 },
      { competitor: "CompetitorC", price: 27.99 },
    ],
    cost: 12.5,
    margin: 64.3,
  },
  {
    id: "4",
    name: "Laptop Stand Adjustable",
    sku: "LSA-004",
    currentPrice: 54.99,
    suggestedPrice: 59.99,
    competitorPrices: [
      { competitor: "CompetitorA", price: 59.99 },
      { competitor: "CompetitorB", price: 49.99 },
      { competitor: "CompetitorC", price: 54.99 },
    ],
    cost: 22.0,
    margin: 60.0,
  },
  {
    id: "5",
    name: "Mechanical Keyboard RGB",
    sku: "MKR-005",
    currentPrice: 139.99,
    suggestedPrice: 129.99,
    competitorPrices: [
      { competitor: "CompetitorA", price: 134.99 },
      { competitor: "CompetitorB", price: 129.99 },
      { competitor: "CompetitorC", price: 144.99 },
    ],
    cost: 58.0,
    margin: 58.6,
  },
];

const pendingChanges: PriceChange[] = [
  {
    id: "pc1",
    productId: "1",
    productName: "Wireless Earbuds Pro",
    currentPrice: 74.99,
    suggestedPrice: 71.99,
    reason: "CompetitorB dropped price to $69.99. Suggested price maintains 55.5% margin while staying competitive.",
    agentId: "pricing-agent",
    timestamp: new Date(Date.now() - 600000),
    status: "pending",
    estimatedImpact: "+$1,890 weekly revenue (projected 12% unit increase)",
  },
  {
    id: "pc2",
    productId: "3",
    productName: "USB-C Hub 7-in-1",
    currentPrice: 34.99,
    suggestedPrice: 29.99,
    reason: "Significant competitor undercutting. CompetitorA at $24.99. Price decrease to protect market share.",
    agentId: "pricing-agent",
    timestamp: new Date(Date.now() - 1800000),
    status: "pending",
    estimatedImpact: "+$2,100 weekly revenue (projected 28% unit increase)",
  },
  {
    id: "pc3",
    productId: "5",
    productName: "Mechanical Keyboard RGB",
    currentPrice: 139.99,
    suggestedPrice: 129.99,
    reason: "Weekend promotion optimization. CompetitorB matching at $129.99. Temporary price match recommended.",
    agentId: "pricing-agent",
    timestamp: new Date(Date.now() - 3600000),
    status: "pending",
    estimatedImpact: "+$3,200 weekend revenue (projected 22% unit increase)",
  },
];

const priceHistoryData = [
  { date: "Jan 1", price: 79.99, competitor: 82.99 },
  { date: "Jan 8", price: 79.99, competitor: 79.99 },
  { date: "Jan 15", price: 77.99, competitor: 78.99 },
  { date: "Jan 22", price: 77.99, competitor: 76.99 },
  { date: "Jan 29", price: 74.99, competitor: 74.99 },
  { date: "Feb 5", price: 74.99, competitor: 73.99 },
  { date: "Feb 12", price: 74.99, competitor: 72.99 },
  { date: "Feb 19", price: 74.99, competitor: 71.99 },
  { date: "Feb 26", price: 74.99, competitor: 69.99 },
  { date: "Mar 5", price: 74.99, competitor: 69.99 },
];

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
  const [changes, setChanges] = useState(pendingChanges);
  const [selectedProduct, setSelectedProduct] = useState<string | null>(null);

  const handleApprove = (id: string) => {
    setChanges((prev) =>
      prev.map((c) => (c.id === id ? { ...c, status: "approved" as const } : c))
    );
  };

  const handleReject = (id: string) => {
    setChanges((prev) =>
      prev.map((c) => (c.id === id ? { ...c, status: "rejected" as const } : c))
    );
  };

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
            {changes.filter((c) => c.status === "pending").length > 0 && (
              <Badge variant="destructive" className="ml-2 text-[10px] px-1.5 py-0">
                {changes.filter((c) => c.status === "pending").length}
              </Badge>
            )}
          </TabsTrigger>
          <TabsTrigger value="history">Price History</TabsTrigger>
        </TabsList>

        <TabsContent value="products">
          <Card>
            <CardContent className="p-0">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Product</TableHead>
                    <TableHead>SKU</TableHead>
                    <TableHead className="text-right">Current Price</TableHead>
                    <TableHead className="text-right">Suggested</TableHead>
                    <TableHead className="text-right">Competitor Range</TableHead>
                    <TableHead className="text-right">Cost</TableHead>
                    <TableHead className="text-right">Margin</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {products.map((product) => {
                    const minComp = Math.min(
                      ...product.competitorPrices.map((c) => c.price)
                    );
                    const maxComp = Math.max(
                      ...product.competitorPrices.map((c) => c.price)
                    );

                    return (
                      <TableRow key={product.id}>
                        <TableCell className="font-medium">
                          {product.name}
                        </TableCell>
                        <TableCell className="text-muted-foreground text-xs">
                          {product.sku}
                        </TableCell>
                        <TableCell className="text-right font-medium">
                          {formatCurrency(product.currentPrice)}
                        </TableCell>
                        <TableCell className="text-right">
                          {product.suggestedPrice ? (
                            <span
                              className={`flex items-center justify-end gap-1 font-medium ${
                                product.suggestedPrice < product.currentPrice
                                  ? "text-red-400"
                                  : "text-emerald-400"
                              }`}
                            >
                              {product.suggestedPrice < product.currentPrice ? (
                                <TrendingDown className="h-3 w-3" />
                              ) : (
                                <TrendingUp className="h-3 w-3" />
                              )}
                              {formatCurrency(product.suggestedPrice)}
                            </span>
                          ) : (
                            <span className="text-muted-foreground">-</span>
                          )}
                        </TableCell>
                        <TableCell className="text-right text-xs text-muted-foreground">
                          {formatCurrency(minComp)} - {formatCurrency(maxComp)}
                        </TableCell>
                        <TableCell className="text-right text-muted-foreground">
                          {formatCurrency(product.cost)}
                        </TableCell>
                        <TableCell className="text-right">
                          <Badge
                            variant={product.margin > 55 ? "active" : product.margin > 40 ? "idle" : "error"}
                          >
                            {product.margin.toFixed(1)}%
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

        <TabsContent value="queue">
          <div className="space-y-4">
            {changes.map((change) => (
              <Card key={change.id}>
                <CardContent className="p-5">
                  <div className="flex items-start justify-between">
                    <div className="flex-1">
                      <div className="flex items-center gap-3">
                        <h3 className="text-sm font-semibold text-foreground">
                          {change.productName}
                        </h3>
                        <Badge
                          variant={
                            change.status === "pending"
                              ? "warning"
                              : change.status === "approved"
                              ? "active"
                              : "error"
                          }
                        >
                          {change.status}
                        </Badge>
                      </div>
                      <div className="flex items-center gap-2 mt-2">
                        <span className="text-lg font-bold text-muted-foreground line-through">
                          {formatCurrency(change.currentPrice)}
                        </span>
                        <span className="text-lg font-bold text-foreground">
                          {formatCurrency(change.suggestedPrice)}
                        </span>
                        <span
                          className={`text-sm font-medium ${
                            change.suggestedPrice < change.currentPrice
                              ? "text-red-400"
                              : "text-emerald-400"
                          }`}
                        >
                          (
                          {(
                            ((change.suggestedPrice - change.currentPrice) /
                              change.currentPrice) *
                            100
                          ).toFixed(1)}
                          %)
                        </span>
                      </div>
                      <p className="text-sm text-muted-foreground mt-2">
                        {change.reason}
                      </p>
                      <p className="text-xs text-emerald-400 mt-1 font-medium">
                        {change.estimatedImpact}
                      </p>
                    </div>
                    {change.status === "pending" && (
                      <div className="flex gap-2 ml-4">
                        <Button
                          size="sm"
                          onClick={() => handleApprove(change.id)}
                        >
                          <CheckCircle className="h-4 w-4 mr-1" />
                          Approve
                        </Button>
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => handleReject(change.id)}
                        >
                          <XCircle className="h-4 w-4 mr-1" />
                          Reject
                        </Button>
                      </div>
                    )}
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        </TabsContent>

        <TabsContent value="history">
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle className="flex items-center gap-2">
                  <History className="h-4 w-4" />
                  Price History — {products.find((p) => p.id === (selectedProduct || "1"))?.name || "Select a product"}
                </CardTitle>
                <div className="flex gap-2">
                  {products.map((p) => (
                    <Button
                      key={p.id}
                      variant={selectedProduct === p.id || (!selectedProduct && p.id === "1") ? "default" : "outline"}
                      size="sm"
                      className="text-xs"
                      onClick={() => setSelectedProduct(p.id)}
                    >
                      {p.name.split(" ").slice(0, 2).join(" ")}
                    </Button>
                  ))}
                </div>
              </div>
            </CardHeader>
            <CardContent>
              <div className="h-[300px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={priceHistoryData}>
                    <defs>
                      <linearGradient id="priceGrad" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#34d399" stopOpacity={0.3} />
                        <stop offset="95%" stopColor="#34d399" stopOpacity={0} />
                      </linearGradient>
                      <linearGradient id="compGrad" x1="0" y1="0" x2="0" y2="1">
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
                      dataKey="price"
                      stroke="#34d399"
                      fill="url(#priceGrad)"
                      strokeWidth={2}
                      name="Your Price"
                    />
                    <Area
                      type="monotone"
                      dataKey="competitor"
                      stroke="#f87171"
                      fill="url(#compGrad)"
                      strokeWidth={2}
                      strokeDasharray="5 5"
                      name="Avg Competitor"
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}
