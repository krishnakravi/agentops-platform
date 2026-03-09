"use client";

import React from "react";
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from "recharts";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { RevenueDataPoint } from "@/lib/types";

const MOCK_REVENUE_DATA: RevenueDataPoint[] = [
  { date: "Feb 1", shopify: 4200, amazon: 3800, ebay: 1200, total: 9200 },
  { date: "Feb 3", shopify: 4500, amazon: 4100, ebay: 1100, total: 9700 },
  { date: "Feb 5", shopify: 3900, amazon: 4300, ebay: 1400, total: 9600 },
  { date: "Feb 7", shopify: 5100, amazon: 3900, ebay: 1300, total: 10300 },
  { date: "Feb 9", shopify: 4800, amazon: 4500, ebay: 1500, total: 10800 },
  { date: "Feb 11", shopify: 5400, amazon: 4200, ebay: 1600, total: 11200 },
  { date: "Feb 13", shopify: 5200, amazon: 4800, ebay: 1400, total: 11400 },
  { date: "Feb 15", shopify: 5800, amazon: 5100, ebay: 1700, total: 12600 },
  { date: "Feb 17", shopify: 5500, amazon: 4900, ebay: 1800, total: 12200 },
  { date: "Feb 19", shopify: 6100, amazon: 5300, ebay: 1600, total: 13000 },
  { date: "Feb 21", shopify: 5900, amazon: 5500, ebay: 1900, total: 13300 },
  { date: "Feb 23", shopify: 6400, amazon: 5800, ebay: 2000, total: 14200 },
  { date: "Feb 25", shopify: 6200, amazon: 5600, ebay: 1800, total: 13600 },
  { date: "Feb 27", shopify: 6800, amazon: 6100, ebay: 2100, total: 15000 },
  { date: "Mar 1", shopify: 7100, amazon: 6400, ebay: 2200, total: 15700 },
  { date: "Mar 3", shopify: 6900, amazon: 6200, ebay: 2300, total: 15400 },
  { date: "Mar 5", shopify: 7400, amazon: 6700, ebay: 2100, total: 16200 },
  { date: "Mar 7", shopify: 7200, amazon: 6500, ebay: 2400, total: 16100 },
  { date: "Mar 9", shopify: 7800, amazon: 7000, ebay: 2500, total: 17300 },
];

function CustomTooltip({ active, payload, label }: {
  active?: boolean;
  payload?: Array<{ value: number; name: string; color: string }>;
  label?: string;
}) {
  if (!active || !payload) return null;

  return (
    <div className="rounded-lg border border-border bg-card p-3 shadow-lg">
      <p className="text-sm font-medium text-foreground mb-2">{label}</p>
      {payload.map((entry) => (
        <div key={entry.name} className="flex items-center justify-between gap-4 text-xs">
          <div className="flex items-center gap-2">
            <div
              className="h-2 w-2 rounded-full"
              style={{ backgroundColor: entry.color }}
            />
            <span className="text-muted-foreground capitalize">{entry.name}</span>
          </div>
          <span className="font-medium text-foreground">
            ${entry.value.toLocaleString()}
          </span>
        </div>
      ))}
    </div>
  );
}

export function RevenueChart() {
  return (
    <Card>
      <CardHeader className="pb-2">
        <div className="flex items-center justify-between">
          <CardTitle>Revenue Overview</CardTitle>
          <div className="flex items-center gap-4 text-xs">
            <div className="flex items-center gap-1.5">
              <div className="h-2 w-2 rounded-full bg-emerald-400" />
              <span className="text-muted-foreground">Shopify</span>
            </div>
            <div className="flex items-center gap-1.5">
              <div className="h-2 w-2 rounded-full bg-blue-400" />
              <span className="text-muted-foreground">Amazon</span>
            </div>
            <div className="flex items-center gap-1.5">
              <div className="h-2 w-2 rounded-full bg-purple-400" />
              <span className="text-muted-foreground">eBay</span>
            </div>
          </div>
        </div>
      </CardHeader>
      <CardContent>
        <div className="h-[300px] w-full">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart
              data={MOCK_REVENUE_DATA}
              margin={{ top: 10, right: 10, left: 0, bottom: 0 }}
            >
              <defs>
                <linearGradient id="colorShopify" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#34d399" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#34d399" stopOpacity={0} />
                </linearGradient>
                <linearGradient id="colorAmazon" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#60a5fa" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#60a5fa" stopOpacity={0} />
                </linearGradient>
                <linearGradient id="colorEbay" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#c084fc" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#c084fc" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
              <XAxis
                dataKey="date"
                stroke="#64748b"
                fontSize={11}
                tickLine={false}
                axisLine={false}
              />
              <YAxis
                stroke="#64748b"
                fontSize={11}
                tickLine={false}
                axisLine={false}
                tickFormatter={(value) => `$${(value / 1000).toFixed(0)}k`}
              />
              <Tooltip content={<CustomTooltip />} />
              <Area
                type="monotone"
                dataKey="shopify"
                stackId="1"
                stroke="#34d399"
                fill="url(#colorShopify)"
                strokeWidth={2}
              />
              <Area
                type="monotone"
                dataKey="amazon"
                stackId="1"
                stroke="#60a5fa"
                fill="url(#colorAmazon)"
                strokeWidth={2}
              />
              <Area
                type="monotone"
                dataKey="ebay"
                stackId="1"
                stroke="#c084fc"
                fill="url(#colorEbay)"
                strokeWidth={2}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </CardContent>
    </Card>
  );
}
