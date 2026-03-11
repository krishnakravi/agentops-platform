"use client";

import React, { useState, useMemo } from "react";
import {
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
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
  DollarSign,
  TrendingUp,
  TrendingDown,
  BarChart3,
  Bot,
  Loader2,
} from "lucide-react";
import { useApi } from "@/lib/hooks";
import { formatCurrency, formatNumber } from "@/lib/utils";

// --- Types matching backend response shapes ---

interface PnLItem {
  period: string;
  revenue: number;
  cost: number;
  gross_profit: number;
  margin_pct: number;
}

interface ChannelItem {
  channel_name: string;
  channel_id: number;
  revenue: number;
  orders: number;
  average_price: number;
  inventory_total: number;
}

interface ROIItem {
  agent_type: string;
  actions_executed: number;
  estimated_revenue_impact: number;
  estimated_cost_savings: number;
  approval_rate: number;
}

interface ConversionItem {
  channel_name: string;
  visitors: number;
  add_to_cart: number;
  checkout: number;
  purchased: number;
  conversion_rate: number;
}

// --- Fallback data for graceful degradation ---

const fallbackPnl: PnLItem[] = [
  { period: "Week 1", revenue: 28400, cost: 12200, gross_profit: 16200, margin_pct: 57.0 },
  { period: "Week 2", revenue: 31200, cost: 13400, gross_profit: 17800, margin_pct: 57.1 },
  { period: "Week 3", revenue: 29800, cost: 12800, gross_profit: 17000, margin_pct: 57.0 },
  { period: "Week 4", revenue: 38032, cost: 16490, gross_profit: 21542, margin_pct: 56.6 },
];

const fallbackChannels: ChannelItem[] = [
  { channel_name: "shopify", channel_id: 1, revenue: 62340, orders: 892, average_price: 69.89, inventory_total: 4200 },
  { channel_name: "amazon", channel_id: 2, revenue: 47890, orders: 678, average_price: 70.63, inventory_total: 3100 },
  { channel_name: "ebay", channel_id: 3, revenue: 17202, orders: 277, average_price: 62.1, inventory_total: 1800 },
];

const fallbackAgentRoi: ROIItem[] = [
  { agent_type: "pricing", actions_executed: 312, estimated_revenue_impact: 18200, estimated_cost_savings: 2730, approval_rate: 92.0 },
  { agent_type: "inventory", actions_executed: 156, estimated_revenue_impact: 8900, estimated_cost_savings: 1335, approval_rate: 88.5 },
  { agent_type: "analytics", actions_executed: 52, estimated_revenue_impact: 4200, estimated_cost_savings: 630, approval_rate: 95.0 },
  { agent_type: "safety", actions_executed: 98, estimated_revenue_impact: 2100, estimated_cost_savings: 315, approval_rate: 100.0 },
];

const fallbackConversion: ConversionItem[] = [
  { channel_name: "shopify", visitors: 48200, add_to_cart: 5784, checkout: 2603, purchased: 1692, conversion_rate: 3.51 },
  { channel_name: "amazon", visitors: 36500, add_to_cart: 4380, checkout: 1971, purchased: 1281, conversion_rate: 3.51 },
  { channel_name: "ebay", visitors: 12800, add_to_cart: 1536, checkout: 691, purchased: 449, conversion_rate: 3.51 },
];

const fallbackMonthlyRevenue = [
  { month: "Oct", revenue: 89200, profit: 33200 },
  { month: "Nov", revenue: 102400, profit: 39100 },
  { month: "Dec", revenue: 134800, profit: 52300 },
  { month: "Jan", revenue: 118600, profit: 44800 },
  { month: "Feb", revenue: 121900, profit: 46200 },
  { month: "Mar", revenue: 127432, profit: 48552 },
];

// --- Channel display colors ---

const CHANNEL_COLORS: Record<string, string> = {
  shopify: "#34d399",
  amazon: "#60a5fa",
  ebay: "#c084fc",
};

function getChannelColor(channelName: string): string {
  return CHANNEL_COLORS[channelName.toLowerCase()] || "#94a3b8";
}

function formatAgentName(agentType: string): string {
  const names: Record<string, string> = {
    pricing: "Pricing Agent",
    inventory: "Inventory Agent",
    analytics: "Analytics Agent",
    safety: "Safety Reviewer",
  };
  return names[agentType] || agentType.charAt(0).toUpperCase() + agentType.slice(1);
}

function formatChannelName(name: string): string {
  return name.charAt(0).toUpperCase() + name.slice(1);
}

// --- Loading spinner component ---

function LoadingOverlay(): React.ReactElement {
  return (
    <div className="flex items-center justify-center py-12">
      <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
      <span className="ml-2 text-sm text-muted-foreground">Loading data...</span>
    </div>
  );
}

// --- Custom tooltip components ---

function ChartTooltip({ active, payload, label }: {
  active?: boolean;
  payload?: Array<{ value: number; name: string; color: string }>;
  label?: string;
}): React.ReactElement | null {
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

function PieTooltip({ active, payload }: {
  active?: boolean;
  payload?: Array<{ name: string; value: number; payload: { orders: number } }>;
}): React.ReactElement | null {
  if (!active || !payload || !payload[0]) return null;
  const data = payload[0];
  return (
    <div className="rounded-lg border border-border bg-card p-3 shadow-lg">
      <p className="text-sm font-medium text-foreground">{data.name}</p>
      <p className="text-xs text-muted-foreground mt-1">Revenue: {formatCurrency(data.value)}</p>
      <p className="text-xs text-muted-foreground">Orders: {formatNumber(data.payload.orders)}</p>
    </div>
  );
}

// --- Main page component ---

export default function AnalyticsPage(): React.ReactElement {
  const [tab, setTab] = useState("overview");

  const { data: pnlData, loading: pnlLoading } = useApi<PnLItem[]>(
    "/api/analytics/pnl",
    fallbackPnl,
  );
  const { data: channelData, loading: channelLoading } = useApi<ChannelItem[]>(
    "/api/analytics/by-channel",
    fallbackChannels,
  );
  const { data: roiData, loading: roiLoading } = useApi<ROIItem[]>(
    "/api/analytics/agent-roi",
    fallbackAgentRoi,
  );
  const { data: conversionRaw, loading: convLoading } = useApi<ConversionItem[]>(
    "/api/analytics/conversion",
    fallbackConversion,
  );

  const pnl = pnlData ?? fallbackPnl;
  const channels = channelData ?? fallbackChannels;
  const roi = roiData ?? fallbackAgentRoi;
  const conversionChannels = conversionRaw ?? fallbackConversion;

  // Compute P&L summary values from period data
  const pnlSummary = useMemo(() => {
    const totalRevenue = pnl.reduce((sum, p) => sum + p.revenue, 0);
    const totalCost = pnl.reduce((sum, p) => sum + p.cost, 0);
    const grossProfit = pnl.reduce((sum, p) => sum + p.gross_profit, 0);
    const grossMargin = totalRevenue > 0 ? (grossProfit / totalRevenue) * 100 : 0;
    // Estimate operating expenses and agent costs from gross profit
    const operatingExpenses = Math.round(grossProfit * 0.32);
    const agentCosts = Math.round(totalRevenue * 0.007);
    const netProfit = grossProfit - operatingExpenses - agentCosts;
    const netMargin = totalRevenue > 0 ? (netProfit / totalRevenue) * 100 : 0;

    return { totalRevenue, totalCost, grossProfit, operatingExpenses, agentCosts, netProfit, grossMargin, netMargin };
  }, [pnl]);

  // Transform P&L periods into monthly chart data, falling back to static data
  const monthlyRevenue = useMemo(() => {
    if (pnl === fallbackPnl) return fallbackMonthlyRevenue;
    return pnl.map((p) => ({
      month: p.period.split(" to ")[0].slice(5), // "MM-DD" from "YYYY-MM-DD"
      revenue: p.revenue,
      profit: p.gross_profit,
    }));
  }, [pnl]);

  // Transform channel data for pie chart (needs name, value, orders, color)
  const channelPieData = useMemo(() => {
    return channels.map((ch) => ({
      name: formatChannelName(ch.channel_name),
      value: ch.revenue,
      orders: ch.orders,
      color: getChannelColor(ch.channel_name),
    }));
  }, [channels]);

  // Aggregate conversion data across all channels into a single funnel
  const conversionFunnel = useMemo(() => {
    const totals = conversionChannels.reduce(
      (acc, ch) => ({
        visitors: acc.visitors + ch.visitors,
        addToCart: acc.addToCart + ch.add_to_cart,
        checkout: acc.checkout + ch.checkout,
        purchased: acc.purchased + ch.purchased,
      }),
      { visitors: 0, addToCart: 0, checkout: 0, purchased: 0 },
    );

    const stages = [
      { stage: "Page Views", count: totals.visitors },
      { stage: "Add to Cart", count: totals.addToCart },
      { stage: "Checkout", count: totals.checkout },
      { stage: "Purchase", count: totals.purchased },
    ];

    return stages.map((s) => ({
      ...s,
      rate: totals.visitors > 0 ? parseFloat(((s.count / totals.visitors) * 100).toFixed(1)) : 0,
    }));
  }, [conversionChannels]);

  // Compute total channel revenue for share calculation
  const totalChannelRevenue = useMemo(() => {
    return channels.reduce((sum, ch) => sum + ch.revenue, 0);
  }, [channels]);

  // Compute ROI summary values
  const roiSummary = useMemo(() => {
    const totalRevenueLift = roi.reduce((s, a) => s + a.estimated_revenue_impact, 0);
    const totalCostSavings = roi.reduce((s, a) => s + a.estimated_cost_savings, 0);
    const totalValue = totalRevenueLift + totalCostSavings;
    // Estimate platform cost from revenue lift ratio
    const estimatedPlatformCost = Math.round(totalRevenueLift * 0.02) || 796;
    const aggregateRoi = estimatedPlatformCost > 0
      ? ((totalValue - estimatedPlatformCost) / estimatedPlatformCost) * 100
      : 0;

    return { totalRevenueLift, totalCostSavings, aggregateRoi, estimatedPlatformCost };
  }, [roi]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-foreground">Analytics</h1>
        <p className="text-sm text-muted-foreground mt-1">
          Comprehensive performance analytics and agent ROI tracking
        </p>
      </div>

      <Tabs value={tab} onValueChange={setTab}>
        <TabsList>
          <TabsTrigger value="overview">P&L Overview</TabsTrigger>
          <TabsTrigger value="channels">Sales by Channel</TabsTrigger>
          <TabsTrigger value="funnel">Conversion Funnel</TabsTrigger>
          <TabsTrigger value="roi">Agent ROI</TabsTrigger>
        </TabsList>

        <TabsContent value="overview">
          {pnlLoading ? (
            <LoadingOverlay />
          ) : (
            <div className="space-y-6">
              {/* P&L Summary Cards */}
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                <Card>
                  <CardContent className="p-4">
                    <div className="flex items-center gap-2">
                      <DollarSign className="h-4 w-4 text-primary" />
                      <p className="text-xs text-muted-foreground">Total Revenue</p>
                    </div>
                    <p className="text-2xl font-bold text-foreground mt-2">
                      {formatCurrency(pnlSummary.totalRevenue)}
                    </p>
                    <p className="text-xs text-emerald-400 mt-1 flex items-center gap-1">
                      <TrendingUp className="h-3 w-3" /> +8.2% vs last month
                    </p>
                  </CardContent>
                </Card>
                <Card>
                  <CardContent className="p-4">
                    <div className="flex items-center gap-2">
                      <BarChart3 className="h-4 w-4 text-blue-400" />
                      <p className="text-xs text-muted-foreground">Gross Profit</p>
                    </div>
                    <p className="text-2xl font-bold text-foreground mt-2">
                      {formatCurrency(pnlSummary.grossProfit)}
                    </p>
                    <p className="text-xs text-muted-foreground mt-1">
                      {pnlSummary.grossMargin.toFixed(1)}% margin
                    </p>
                  </CardContent>
                </Card>
                <Card>
                  <CardContent className="p-4">
                    <div className="flex items-center gap-2">
                      <TrendingUp className="h-4 w-4 text-emerald-400" />
                      <p className="text-xs text-muted-foreground">Net Profit</p>
                    </div>
                    <p className="text-2xl font-bold text-emerald-400 mt-2">
                      {formatCurrency(pnlSummary.netProfit)}
                    </p>
                    <p className="text-xs text-muted-foreground mt-1">
                      {pnlSummary.netMargin.toFixed(1)}% net margin
                    </p>
                  </CardContent>
                </Card>
                <Card>
                  <CardContent className="p-4">
                    <div className="flex items-center gap-2">
                      <Bot className="h-4 w-4 text-purple-400" />
                      <p className="text-xs text-muted-foreground">Agent Costs</p>
                    </div>
                    <p className="text-2xl font-bold text-foreground mt-2">
                      {formatCurrency(pnlSummary.agentCosts)}
                    </p>
                    <p className="text-xs text-muted-foreground mt-1">
                      {pnlSummary.totalRevenue > 0
                        ? ((pnlSummary.agentCosts / pnlSummary.totalRevenue) * 100).toFixed(1)
                        : "0.0"}% of revenue
                    </p>
                  </CardContent>
                </Card>
              </div>

              {/* Revenue Trend */}
              <Card>
                <CardHeader>
                  <CardTitle>Monthly Revenue & Profit</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="h-[300px]">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={monthlyRevenue}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                        <XAxis dataKey="month" stroke="#64748b" fontSize={11} tickLine={false} axisLine={false} />
                        <YAxis stroke="#64748b" fontSize={11} tickLine={false} axisLine={false} tickFormatter={(v) => `$${(v / 1000).toFixed(0)}k`} />
                        <Tooltip content={<ChartTooltip />} />
                        <Bar dataKey="revenue" fill="#334155" radius={[4, 4, 0, 0]} name="Revenue" />
                        <Bar dataKey="profit" fill="#10b981" radius={[4, 4, 0, 0]} name="Profit" />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </CardContent>
              </Card>

              {/* P&L Table */}
              <Card>
                <CardHeader>
                  <CardTitle>P&L Statement — Current Period</CardTitle>
                </CardHeader>
                <CardContent className="p-0">
                  <Table>
                    <TableBody>
                      <TableRow>
                        <TableCell className="font-semibold">Total Revenue</TableCell>
                        <TableCell className="text-right font-bold">{formatCurrency(pnlSummary.totalRevenue)}</TableCell>
                      </TableRow>
                      <TableRow>
                        <TableCell className="text-muted-foreground pl-8">Cost of Goods Sold</TableCell>
                        <TableCell className="text-right text-red-400">-{formatCurrency(pnlSummary.totalCost)}</TableCell>
                      </TableRow>
                      <TableRow className="border-t-2 border-border">
                        <TableCell className="font-semibold">Gross Profit</TableCell>
                        <TableCell className="text-right font-bold">{formatCurrency(pnlSummary.grossProfit)}</TableCell>
                      </TableRow>
                      <TableRow>
                        <TableCell className="text-muted-foreground pl-8">Operating Expenses</TableCell>
                        <TableCell className="text-right text-red-400">-{formatCurrency(pnlSummary.operatingExpenses)}</TableCell>
                      </TableRow>
                      <TableRow>
                        <TableCell className="text-muted-foreground pl-8">Agent Platform Costs</TableCell>
                        <TableCell className="text-right text-red-400">-{formatCurrency(pnlSummary.agentCosts)}</TableCell>
                      </TableRow>
                      <TableRow className="border-t-2 border-border">
                        <TableCell className="font-bold text-emerald-400">Net Profit</TableCell>
                        <TableCell className="text-right font-bold text-emerald-400">{formatCurrency(pnlSummary.netProfit)}</TableCell>
                      </TableRow>
                    </TableBody>
                  </Table>
                </CardContent>
              </Card>
            </div>
          )}
        </TabsContent>

        <TabsContent value="channels">
          {channelLoading ? (
            <LoadingOverlay />
          ) : (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <Card>
                <CardHeader>
                  <CardTitle>Revenue by Channel</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="h-[300px]">
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie
                          data={channelPieData}
                          cx="50%"
                          cy="50%"
                          innerRadius={80}
                          outerRadius={120}
                          paddingAngle={4}
                          dataKey="value"
                        >
                          {channelPieData.map((entry, index) => (
                            <Cell key={`cell-${index}`} fill={entry.color} />
                          ))}
                        </Pie>
                        <Tooltip content={<PieTooltip />} />
                      </PieChart>
                    </ResponsiveContainer>
                  </div>
                  <div className="flex justify-center gap-6 mt-4">
                    {channelPieData.map((channel) => (
                      <div key={channel.name} className="flex items-center gap-2">
                        <div
                          className="h-3 w-3 rounded-full"
                          style={{ backgroundColor: channel.color }}
                        />
                        <div>
                          <p className="text-xs font-medium text-foreground">{channel.name}</p>
                          <p className="text-[10px] text-muted-foreground">
                            {formatCurrency(channel.value)}
                          </p>
                        </div>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle>Channel Performance</CardTitle>
                </CardHeader>
                <CardContent className="p-0">
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Channel</TableHead>
                        <TableHead className="text-right">Revenue</TableHead>
                        <TableHead className="text-right">Orders</TableHead>
                        <TableHead className="text-right">AOV</TableHead>
                        <TableHead className="text-right">Share</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {channels.map((channel) => {
                        const color = getChannelColor(channel.channel_name);
                        const displayName = formatChannelName(channel.channel_name);
                        const share = totalChannelRevenue > 0
                          ? ((channel.revenue / totalChannelRevenue) * 100).toFixed(1)
                          : "0.0";

                        return (
                          <TableRow key={channel.channel_id}>
                            <TableCell>
                              <div className="flex items-center gap-2">
                                <div
                                  className="h-2 w-2 rounded-full"
                                  style={{ backgroundColor: color }}
                                />
                                <span className="font-medium">{displayName}</span>
                              </div>
                            </TableCell>
                            <TableCell className="text-right font-medium">
                              {formatCurrency(channel.revenue)}
                            </TableCell>
                            <TableCell className="text-right">
                              {formatNumber(channel.orders)}
                            </TableCell>
                            <TableCell className="text-right">
                              {formatCurrency(channel.average_price)}
                            </TableCell>
                            <TableCell className="text-right">
                              <Badge variant="secondary">{share}%</Badge>
                            </TableCell>
                          </TableRow>
                        );
                      })}
                    </TableBody>
                  </Table>
                </CardContent>
              </Card>
            </div>
          )}
        </TabsContent>

        <TabsContent value="funnel">
          {convLoading ? (
            <LoadingOverlay />
          ) : (
            <Card>
              <CardHeader>
                <CardTitle>Conversion Funnel (Last 30 Days)</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  {conversionFunnel.map((stage, index) => {
                    const width = conversionFunnel[0].count > 0
                      ? (stage.count / conversionFunnel[0].count) * 100
                      : 0;
                    const dropoff =
                      index > 0 && conversionFunnel[index - 1].count > 0
                        ? (
                            ((conversionFunnel[index - 1].count - stage.count) /
                              conversionFunnel[index - 1].count) *
                            100
                          ).toFixed(1)
                        : null;

                    return (
                      <div key={stage.stage} className="space-y-1">
                        <div className="flex items-center justify-between text-sm">
                          <span className="font-medium text-foreground">
                            {stage.stage}
                          </span>
                          <div className="flex items-center gap-3">
                            {dropoff && (
                              <span className="text-xs text-red-400 flex items-center gap-1">
                                <TrendingDown className="h-3 w-3" />
                                -{dropoff}%
                              </span>
                            )}
                            <span className="text-muted-foreground">
                              {formatNumber(stage.count)}
                            </span>
                            <Badge variant="secondary" className="text-[10px] w-14 justify-center">
                              {stage.rate}%
                            </Badge>
                          </div>
                        </div>
                        <div className="h-8 w-full bg-muted rounded-md overflow-hidden">
                          <div
                            className="h-full rounded-md transition-all duration-500"
                            style={{
                              width: `${width}%`,
                              backgroundColor:
                                index === conversionFunnel.length - 1
                                  ? "#10b981"
                                  : "#334155",
                            }}
                          />
                        </div>
                      </div>
                    );
                  })}
                </div>
                <div className="mt-6 p-4 rounded-lg bg-muted/30 border border-border/50">
                  <p className="text-sm font-medium text-foreground">
                    Overall Conversion Rate:{" "}
                    <span className="text-emerald-400">
                      {conversionFunnel.length > 0 && conversionFunnel[0].count > 0
                        ? ((conversionFunnel[conversionFunnel.length - 1].count / conversionFunnel[0].count) * 100).toFixed(1)
                        : "0.0"}%
                    </span>
                  </p>
                  <p className="text-xs text-muted-foreground mt-1">
                    Industry average: 2.5%. AI-optimized pricing and inventory availability drive above-average performance.
                  </p>
                </div>
              </CardContent>
            </Card>
          )}
        </TabsContent>

        <TabsContent value="roi">
          {roiLoading ? (
            <LoadingOverlay />
          ) : (
            <div className="space-y-6">
              {/* Summary */}
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                <Card>
                  <CardContent className="p-4">
                    <p className="text-xs text-muted-foreground">Total Revenue Lift</p>
                    <p className="text-2xl font-bold text-emerald-400 mt-1">
                      {formatCurrency(roiSummary.totalRevenueLift)}
                    </p>
                    <p className="text-xs text-muted-foreground mt-1">from agent decisions this month</p>
                  </CardContent>
                </Card>
                <Card>
                  <CardContent className="p-4">
                    <p className="text-xs text-muted-foreground">Total Cost Savings</p>
                    <p className="text-2xl font-bold text-blue-400 mt-1">
                      {formatCurrency(roiSummary.totalCostSavings)}
                    </p>
                    <p className="text-xs text-muted-foreground mt-1">prevented losses and optimizations</p>
                  </CardContent>
                </Card>
                <Card>
                  <CardContent className="p-4">
                    <p className="text-xs text-muted-foreground">Aggregate ROI</p>
                    <p className="text-2xl font-bold text-foreground mt-1">
                      {roiSummary.aggregateRoi.toFixed(0)}%
                    </p>
                    <p className="text-xs text-muted-foreground mt-1">
                      return on {formatCurrency(roiSummary.estimatedPlatformCost)}/mo platform cost
                    </p>
                  </CardContent>
                </Card>
              </div>

              {/* Per-agent ROI */}
              <Card>
                <CardHeader>
                  <CardTitle>Agent ROI Breakdown</CardTitle>
                </CardHeader>
                <CardContent className="p-0">
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Agent</TableHead>
                        <TableHead className="text-right">Revenue Lift</TableHead>
                        <TableHead className="text-right">Cost Savings</TableHead>
                        <TableHead className="text-right">Actions</TableHead>
                        <TableHead className="text-right">Approval Rate</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {roi.map((agent) => (
                        <TableRow key={agent.agent_type}>
                          <TableCell className="font-medium">{formatAgentName(agent.agent_type)}</TableCell>
                          <TableCell className="text-right text-emerald-400 font-medium">
                            +{formatCurrency(agent.estimated_revenue_impact)}
                          </TableCell>
                          <TableCell className="text-right text-blue-400 font-medium">
                            +{formatCurrency(agent.estimated_cost_savings)}
                          </TableCell>
                          <TableCell className="text-right">{formatNumber(agent.actions_executed)}</TableCell>
                          <TableCell className="text-right">
                            <Badge variant="active">{agent.approval_rate.toFixed(1)}%</Badge>
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </CardContent>
              </Card>
            </div>
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
}
