"use client";

import React from "react";
import { DollarSign, ShoppingCart, TrendingUp, Bot } from "lucide-react";
import { KPICard } from "@/components/dashboard/kpi-card";
import { AgentActivityFeed } from "@/components/dashboard/agent-activity-feed";
import { RevenueChart } from "@/components/dashboard/revenue-chart";
import { AgentStatusGrid } from "@/components/dashboard/agent-status-grid";
import { AlertsPanel } from "@/components/dashboard/alerts-panel";

export default function DashboardPage() {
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
          value="$127,432"
          change={12.5}
          changeLabel="vs last 30 days"
          icon={<DollarSign className="h-5 w-5" />}
        />
        <KPICard
          title="Total Orders"
          value="1,847"
          change={8.2}
          changeLabel="vs last 30 days"
          icon={<ShoppingCart className="h-5 w-5" />}
        />
        <KPICard
          title="Avg Order Value"
          value="$68.94"
          change={3.1}
          changeLabel="vs last 30 days"
          icon={<TrendingUp className="h-5 w-5" />}
        />
        <KPICard
          title="Active Agents"
          value="4 / 4"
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
