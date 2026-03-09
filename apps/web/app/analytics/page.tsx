"use client";

import React, { useState } from "react";
import {
  AreaChart,
  Area,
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
  Legend,
  Funnel,
  FunnelChart,
  LabelList,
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
} from "lucide-react";
import { formatCurrency, formatNumber } from "@/lib/utils";

const pnlData = {
  totalRevenue: 127432,
  costOfGoods: 54890,
  grossProfit: 72542,
  operatingExpenses: 23100,
  agentCosts: 890,
  netProfit: 48552,
  grossMargin: 56.9,
  netMargin: 38.1,
};

const channelSalesData = [
  { name: "Shopify", value: 62340, orders: 892, color: "#34d399" },
  { name: "Amazon", value: 47890, orders: 678, color: "#60a5fa" },
  { name: "eBay", value: 17202, orders: 277, color: "#c084fc" },
];

const funnelData = [
  { name: "Page Views", value: 48200, fill: "#334155" },
  { name: "Product Views", value: 22400, fill: "#475569" },
  { name: "Add to Cart", value: 8960, fill: "#64748b" },
  { name: "Checkout", value: 3580, fill: "#94a3b8" },
  { name: "Purchase", value: 1847, fill: "#10b981" },
];

const conversionData = [
  { stage: "Page Views", count: 48200, rate: 100 },
  { stage: "Product Views", count: 22400, rate: 46.5 },
  { stage: "Add to Cart", count: 8960, rate: 18.6 },
  { stage: "Checkout", count: 3580, rate: 7.4 },
  { stage: "Purchase", count: 1847, rate: 3.8 },
];

const agentROI = [
  {
    name: "Pricing Agent",
    revenueLift: 18200,
    costSavings: 3400,
    actions: 312,
    monthlyCost: 299,
    roi: 7220,
  },
  {
    name: "Inventory Agent",
    revenueLift: 8900,
    costSavings: 5600,
    actions: 156,
    monthlyCost: 199,
    roi: 7286,
  },
  {
    name: "Analytics Agent",
    revenueLift: 4200,
    costSavings: 1800,
    actions: 52,
    monthlyCost: 149,
    roi: 4027,
  },
  {
    name: "Safety Reviewer",
    revenueLift: 2100,
    costSavings: 12400,
    actions: 98,
    monthlyCost: 149,
    roi: 9732,
  },
];

const monthlyRevenue = [
  { month: "Oct", revenue: 89200, profit: 33200 },
  { month: "Nov", revenue: 102400, profit: 39100 },
  { month: "Dec", revenue: 134800, profit: 52300 },
  { month: "Jan", revenue: 118600, profit: 44800 },
  { month: "Feb", revenue: 121900, profit: 46200 },
  { month: "Mar", revenue: 127432, profit: 48552 },
];

function ChartTooltip({ active, payload, label }: {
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

function PieTooltip({ active, payload }: {
  active?: boolean;
  payload?: Array<{ name: string; value: number; payload: { orders: number } }>;
}) {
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

export default function AnalyticsPage() {
  const [tab, setTab] = useState("overview");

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
                    {formatCurrency(pnlData.totalRevenue)}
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
                    {formatCurrency(pnlData.grossProfit)}
                  </p>
                  <p className="text-xs text-muted-foreground mt-1">
                    {pnlData.grossMargin}% margin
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
                    {formatCurrency(pnlData.netProfit)}
                  </p>
                  <p className="text-xs text-muted-foreground mt-1">
                    {pnlData.netMargin}% net margin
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
                    {formatCurrency(pnlData.agentCosts)}
                  </p>
                  <p className="text-xs text-muted-foreground mt-1">
                    0.7% of revenue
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
                <CardTitle>P&L Statement — March 2026</CardTitle>
              </CardHeader>
              <CardContent className="p-0">
                <Table>
                  <TableBody>
                    <TableRow>
                      <TableCell className="font-semibold">Total Revenue</TableCell>
                      <TableCell className="text-right font-bold">{formatCurrency(pnlData.totalRevenue)}</TableCell>
                    </TableRow>
                    <TableRow>
                      <TableCell className="text-muted-foreground pl-8">Cost of Goods Sold</TableCell>
                      <TableCell className="text-right text-red-400">-{formatCurrency(pnlData.costOfGoods)}</TableCell>
                    </TableRow>
                    <TableRow className="border-t-2 border-border">
                      <TableCell className="font-semibold">Gross Profit</TableCell>
                      <TableCell className="text-right font-bold">{formatCurrency(pnlData.grossProfit)}</TableCell>
                    </TableRow>
                    <TableRow>
                      <TableCell className="text-muted-foreground pl-8">Operating Expenses</TableCell>
                      <TableCell className="text-right text-red-400">-{formatCurrency(pnlData.operatingExpenses)}</TableCell>
                    </TableRow>
                    <TableRow>
                      <TableCell className="text-muted-foreground pl-8">Agent Platform Costs</TableCell>
                      <TableCell className="text-right text-red-400">-{formatCurrency(pnlData.agentCosts)}</TableCell>
                    </TableRow>
                    <TableRow className="border-t-2 border-border">
                      <TableCell className="font-bold text-emerald-400">Net Profit</TableCell>
                      <TableCell className="text-right font-bold text-emerald-400">{formatCurrency(pnlData.netProfit)}</TableCell>
                    </TableRow>
                  </TableBody>
                </Table>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="channels">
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
                        data={channelSalesData}
                        cx="50%"
                        cy="50%"
                        innerRadius={80}
                        outerRadius={120}
                        paddingAngle={4}
                        dataKey="value"
                      >
                        {channelSalesData.map((entry, index) => (
                          <Cell key={`cell-${index}`} fill={entry.color} />
                        ))}
                      </Pie>
                      <Tooltip content={<PieTooltip />} />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
                <div className="flex justify-center gap-6 mt-4">
                  {channelSalesData.map((channel) => (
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
                    {channelSalesData.map((channel) => (
                      <TableRow key={channel.name}>
                        <TableCell>
                          <div className="flex items-center gap-2">
                            <div
                              className="h-2 w-2 rounded-full"
                              style={{ backgroundColor: channel.color }}
                            />
                            <span className="font-medium">{channel.name}</span>
                          </div>
                        </TableCell>
                        <TableCell className="text-right font-medium">
                          {formatCurrency(channel.value)}
                        </TableCell>
                        <TableCell className="text-right">
                          {formatNumber(channel.orders)}
                        </TableCell>
                        <TableCell className="text-right">
                          {formatCurrency(channel.value / channel.orders)}
                        </TableCell>
                        <TableCell className="text-right">
                          <Badge variant="secondary">
                            {((channel.value / pnlData.totalRevenue) * 100).toFixed(1)}%
                          </Badge>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="funnel">
          <Card>
            <CardHeader>
              <CardTitle>Conversion Funnel (Last 30 Days)</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-3">
                {conversionData.map((stage, index) => {
                  const width = (stage.count / conversionData[0].count) * 100;
                  const dropoff =
                    index > 0
                      ? (
                          ((conversionData[index - 1].count - stage.count) /
                            conversionData[index - 1].count) *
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
                              index === conversionData.length - 1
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
                  Overall Conversion Rate: <span className="text-emerald-400">3.8%</span>
                </p>
                <p className="text-xs text-muted-foreground mt-1">
                  Industry average: 2.5%. Your store performs 52% above average, driven by AI-optimized pricing and inventory availability.
                </p>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="roi">
          <div className="space-y-6">
            {/* Summary */}
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <Card>
                <CardContent className="p-4">
                  <p className="text-xs text-muted-foreground">Total Revenue Lift</p>
                  <p className="text-2xl font-bold text-emerald-400 mt-1">
                    {formatCurrency(agentROI.reduce((s, a) => s + a.revenueLift, 0))}
                  </p>
                  <p className="text-xs text-muted-foreground mt-1">from agent decisions this month</p>
                </CardContent>
              </Card>
              <Card>
                <CardContent className="p-4">
                  <p className="text-xs text-muted-foreground">Total Cost Savings</p>
                  <p className="text-2xl font-bold text-blue-400 mt-1">
                    {formatCurrency(agentROI.reduce((s, a) => s + a.costSavings, 0))}
                  </p>
                  <p className="text-xs text-muted-foreground mt-1">prevented losses and optimizations</p>
                </CardContent>
              </Card>
              <Card>
                <CardContent className="p-4">
                  <p className="text-xs text-muted-foreground">Aggregate ROI</p>
                  <p className="text-2xl font-bold text-foreground mt-1">
                    {(
                      ((agentROI.reduce((s, a) => s + a.revenueLift + a.costSavings, 0) -
                        agentROI.reduce((s, a) => s + a.monthlyCost, 0)) /
                        agentROI.reduce((s, a) => s + a.monthlyCost, 0)) *
                      100
                    ).toFixed(0)}
                    %
                  </p>
                  <p className="text-xs text-muted-foreground mt-1">
                    return on {formatCurrency(agentROI.reduce((s, a) => s + a.monthlyCost, 0))}/mo platform cost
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
                      <TableHead className="text-right">Monthly Cost</TableHead>
                      <TableHead className="text-right">ROI</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {agentROI.map((agent) => (
                      <TableRow key={agent.name}>
                        <TableCell className="font-medium">{agent.name}</TableCell>
                        <TableCell className="text-right text-emerald-400 font-medium">
                          +{formatCurrency(agent.revenueLift)}
                        </TableCell>
                        <TableCell className="text-right text-blue-400 font-medium">
                          +{formatCurrency(agent.costSavings)}
                        </TableCell>
                        <TableCell className="text-right">{formatNumber(agent.actions)}</TableCell>
                        <TableCell className="text-right text-muted-foreground">
                          {formatCurrency(agent.monthlyCost)}
                        </TableCell>
                        <TableCell className="text-right">
                          <Badge variant="active">{agent.roi.toFixed(0)}%</Badge>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </CardContent>
            </Card>
          </div>
        </TabsContent>
      </Tabs>
    </div>
  );
}
