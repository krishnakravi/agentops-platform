"use client";

import React from "react";
import { DollarSign, ShoppingCart, TrendingUp, Bot } from "lucide-react";
import { KPICard } from "@/components/dashboard/kpi-card";
import { AgentActivityFeed } from "@/components/dashboard/agent-activity-feed";
import { RevenueChart } from "@/components/dashboard/revenue-chart";
import { AgentStatusGrid } from "@/components/dashboard/agent-status-grid";
import { AlertsPanel } from "@/components/dashboard/alerts-panel";
import { useApi } from "@/lib/hooks";
import { formatCurrency, formatNumber } from "@/lib/utils";

interface DashboardOverview {
  kpis: {
    total_revenue: number;
    total_orders: number;
    average_order_value: number;
    active_agents: number;
    total_products: number;
    connected_channels: number;
    pending_actions: number;
    alerts_count: number;
  };
  recent_actions: Array<{
    id: number;
    agent_type: string;
    action_type: string;
    description: string;
    risk_level: string;
    status: string;
    created_at: string;
  }>;
  recent_alerts: Array<{
    id: number;
    type: string;
    severity: string;
    title: string;
    message: string;
    acknowledged: boolean;
    created_at: string;
  }>;
  revenue_trend: Array<{ date: string; revenue: number }>;
}

const FALLBACK_OVERVIEW: DashboardOverview = {
  kpis: {
    total_revenue: 127432,
    total_orders: 1847,
    average_order_value: 68.94,
    active_agents: 4,
    total_products: 5,
    connected_channels: 3,
    pending_actions: 3,
    alerts_count: 4,
  },
  recent_actions: [],
  recent_alerts: [],
  revenue_trend: [],
};

export default function DashboardPage() {
  const { data: overview } = useApi<DashboardOverview>(
    "/api/dashboard/overview",
    FALLBACK_OVERVIEW
  );

  const kpis = overview?.kpis ?? FALLBACK_OVERVIEW.kpis;

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div>
        <h1 className="text-2xl font-bold text-foreground">Dashboard</h1>
        <p className="text-sm text-muted-foreground mt-1">
          Overview of your autonomous agent operations
        </p>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <KPICard
          title="Total Revenue"
          value={formatCurrency(kpis.total_revenue)}
          change={12.5}
          changeLabel="vs last 30 days"
          icon={<DollarSign className="h-5 w-5" />}
        />
        <KPICard
          title="Total Orders"
          value={formatNumber(kpis.total_orders)}
          change={8.2}
          changeLabel="vs last 30 days"
          icon={<ShoppingCart className="h-5 w-5" />}
        />
        <KPICard
          title="Avg Order Value"
          value={formatCurrency(kpis.average_order_value)}
          change={3.1}
          changeLabel="vs last 30 days"
          icon={<TrendingUp className="h-5 w-5" />}
        />
        <KPICard
          title="Active Agents"
          value={`${kpis.active_agents} / 4`}
          change={0}
          changeLabel="All agents operational"
          icon={<Bot className="h-5 w-5" />}
        />
      </div>

      {/* Revenue Chart */}
      <RevenueChart />

      {/* Agent Status + Activity Feed + Alerts */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-1 space-y-6">
          <div>
            <h2 className="text-lg font-semibold text-foreground mb-4">
              Agent Status
            </h2>
            <AgentStatusGrid />
          </div>
        </div>
        <div className="lg:col-span-1">
          <AgentActivityFeed />
        </div>
        <div className="lg:col-span-1">
          <AlertsPanel />
        </div>
      </div>
    </div>
  );
}
