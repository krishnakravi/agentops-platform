"use client";

import React, { useState } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Switch } from "@/components/ui/switch";
import {
  DollarSign,
  Package,
  BarChart3,
  Shield,
  ChevronDown,
  ChevronUp,
  Clock,
  Zap,
  Settings,
} from "lucide-react";
import type { Agent, AgentActivity } from "@/lib/types";
import { timeAgo } from "@/lib/utils";

const agents: Agent[] = [
  {
    id: "pricing-agent",
    name: "Pricing Agent",
    type: "pricing",
    status: "active",
    model: "Claude Sonnet 4",
    lastAction: "Adjusted Wireless Earbuds Pro price from $79.99 to $74.99",
    lastActionTime: new Date(Date.now() - 30000),
    actionsToday: 47,
    actionsThisWeek: 312,
    enabled: true,
    autonomyLevel: "high",
    description:
      "Monitors competitor prices in real-time and optimizes product pricing across Shopify, Amazon, and eBay to maximize revenue while maintaining healthy margins.",
  },
  {
    id: "inventory-agent",
    name: "Inventory Agent",
    type: "inventory",
    status: "active",
    model: "Claude Sonnet 4",
    lastAction: "Triggered reorder for Smart Watch Ultra",
    lastActionTime: new Date(Date.now() - 120000),
    actionsToday: 23,
    actionsThisWeek: 156,
    enabled: true,
    autonomyLevel: "medium",
    description:
      "Manages multi-channel inventory allocation, predicts demand, and automatically triggers reorders when stock levels reach thresholds.",
  },
  {
    id: "analytics-agent",
    name: "Analytics Agent",
    type: "analytics",
    status: "idle",
    model: "Claude Haiku 4.5",
    lastAction: "Generated weekly performance report",
    lastActionTime: new Date(Date.now() - 1200000),
    actionsToday: 8,
    actionsThisWeek: 52,
    enabled: true,
    autonomyLevel: "medium",
    description:
      "Analyzes sales trends across all channels, detects anomalies, identifies opportunities, and generates actionable insights for the merchant.",
  },
  {
    id: "safety-agent",
    name: "Safety Reviewer",
    type: "safety",
    status: "active",
    model: "Claude Opus 4",
    lastAction: "Approved batch of 5 price changes",
    lastActionTime: new Date(Date.now() - 480000),
    actionsToday: 15,
    actionsThisWeek: 98,
    enabled: true,
    autonomyLevel: "low",
    description:
      "Reviews and validates decisions made by other agents against safety guardrails, margin thresholds, and merchant-defined rules before execution.",
  },
];

const recentDecisions: Record<string, AgentActivity[]> = {
  "pricing-agent": [
    {
      id: "pd1",
      agentId: "pricing-agent",
      agentName: "Pricing Agent",
      agentType: "pricing",
      action: "Price Decrease",
      detail: "Wireless Earbuds Pro: $79.99 -> $74.99. Competitor dropped to $72.99 on Amazon. New price maintains 18% margin.",
      timestamp: new Date(Date.now() - 30000),
      impact: "+$2,340 projected weekly revenue",
    },
    {
      id: "pd2",
      agentId: "pricing-agent",
      agentName: "Pricing Agent",
      agentType: "pricing",
      action: "Price Increase",
      detail: "Laptop Stand: $49.99 -> $54.99. Demand increased 28% this week with no competitor pressure.",
      timestamp: new Date(Date.now() - 3600000),
      impact: "+$890 projected weekly margin",
    },
    {
      id: "pd3",
      agentId: "pricing-agent",
      agentName: "Pricing Agent",
      agentType: "pricing",
      action: "Dynamic Discount",
      detail: "Mechanical Keyboard: Applied 10% weekend discount on Shopify only to match Amazon pricing event.",
      timestamp: new Date(Date.now() - 7200000),
      impact: "+15 projected weekend units",
    },
  ],
  "inventory-agent": [
    {
      id: "id1",
      agentId: "inventory-agent",
      agentName: "Inventory Agent",
      agentType: "inventory",
      action: "Reorder Trigger",
      detail: "Smart Watch Ultra: Triggered PO for 200 units. Current stock 23 units, 14-day lead time, projected to sell 45 units in that period.",
      timestamp: new Date(Date.now() - 120000),
    },
    {
      id: "id2",
      agentId: "inventory-agent",
      agentName: "Inventory Agent",
      agentType: "inventory",
      action: "Channel Reallocation",
      detail: "Laptop Stand: Moved 50 units from eBay (slow) to Amazon (high demand). Expected sell-through improvement of 3 days.",
      timestamp: new Date(Date.now() - 900000),
    },
    {
      id: "id3",
      agentId: "inventory-agent",
      agentName: "Inventory Agent",
      agentType: "inventory",
      action: "Overstock Alert",
      detail: "USB-C Hub: Flagged 340 excess units on Shopify. Recommended bundle deal or channel redistribution.",
      timestamp: new Date(Date.now() - 5400000),
    },
  ],
  "analytics-agent": [
    {
      id: "ad1",
      agentId: "analytics-agent",
      agentName: "Analytics Agent",
      agentType: "analytics",
      action: "Trend Detection",
      detail: "USB-C Hub eBay demand up 34% week-over-week. Likely driven by seasonal laptop purchases. Recommended ad spend increase.",
      timestamp: new Date(Date.now() - 300000),
      impact: "High confidence signal",
    },
    {
      id: "ad2",
      agentId: "analytics-agent",
      agentName: "Analytics Agent",
      agentType: "analytics",
      action: "Anomaly Alert",
      detail: "Shopify conversion rate dropped 12% in last 6 hours. Possible checkout issue or competing promotion detected.",
      timestamp: new Date(Date.now() - 1800000),
    },
  ],
  "safety-agent": [
    {
      id: "sd1",
      agentId: "safety-agent",
      agentName: "Safety Reviewer",
      agentType: "safety",
      action: "Batch Approved",
      detail: "Approved 5 Pricing Agent changes. All within 15% max adjustment and 12% minimum margin guardrails.",
      timestamp: new Date(Date.now() - 480000),
    },
    {
      id: "sd2",
      agentId: "safety-agent",
      agentName: "Safety Reviewer",
      agentType: "safety",
      action: "Change Blocked",
      detail: "Blocked Pricing Agent request to reduce Mechanical Keyboard by 18%. Exceeded max single-adjustment threshold of 15%.",
      timestamp: new Date(Date.now() - 7200000),
    },
  ],
};

const agentIcons: Record<string, React.ReactNode> = {
  pricing: <DollarSign className="h-5 w-5" />,
  inventory: <Package className="h-5 w-5" />,
  analytics: <BarChart3 className="h-5 w-5" />,
  safety: <Shield className="h-5 w-5" />,
};

const agentAccentColors: Record<string, string> = {
  pricing: "text-emerald-400 bg-emerald-400/10",
  inventory: "text-blue-400 bg-blue-400/10",
  analytics: "text-purple-400 bg-purple-400/10",
  safety: "text-amber-400 bg-amber-400/10",
};

export default function AgentsPage() {
  const [agentStates, setAgentStates] = useState(
    agents.map((a) => ({ ...a }))
  );
  const [expandedAgent, setExpandedAgent] = useState<string | null>(null);

  const toggleAgent = (id: string) => {
    setAgentStates((prev) =>
      prev.map((a) => (a.id === id ? { ...a, enabled: !a.enabled, status: !a.enabled ? "active" : "paused" } : a))
    );
  };

  const toggleExpanded = (id: string) => {
    setExpandedAgent((prev) => (prev === id ? null : id));
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-foreground">Agents</h1>
          <p className="text-sm text-muted-foreground mt-1">
            Manage and monitor your autonomous AI agents
          </p>
        </div>
        <div className="flex items-center gap-4 text-sm text-muted-foreground">
          <div className="flex items-center gap-2">
            <div className="h-2 w-2 rounded-full bg-emerald-400" />
            <span>{agentStates.filter((a) => a.status === "active").length} Active</span>
          </div>
          <div className="flex items-center gap-2">
            <div className="h-2 w-2 rounded-full bg-amber-400" />
            <span>{agentStates.filter((a) => a.status === "idle").length} Idle</span>
          </div>
          <div className="flex items-center gap-2">
            <div className="h-2 w-2 rounded-full bg-slate-400" />
            <span>{agentStates.filter((a) => a.status === "paused").length} Paused</span>
          </div>
        </div>
      </div>

      <div className="space-y-4">
        {agentStates.map((agent) => (
          <Card key={agent.id} className="overflow-hidden">
            <CardContent className="p-0">
              {/* Agent Header */}
              <div className="p-5">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-4">
                    <div
                      className={`flex h-12 w-12 items-center justify-center rounded-xl ${
                        agentAccentColors[agent.type]
                      }`}
                    >
                      {agentIcons[agent.type]}
                    </div>
                    <div>
                      <div className="flex items-center gap-3">
                        <h3 className="text-base font-semibold text-foreground">
                          {agent.name}
                        </h3>
                        <Badge
                          variant={
                            agent.enabled
                              ? (agent.status as "active" | "idle" | "paused" | "error")
                              : "paused"
                          }
                        >
                          {agent.enabled ? agent.status : "paused"}
                        </Badge>
                      </div>
                      <p className="text-sm text-muted-foreground mt-0.5">
                        {agent.description}
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-4">
                    <Switch
                      checked={agent.enabled}
                      onCheckedChange={() => toggleAgent(agent.id)}
                    />
                  </div>
                </div>

                {/* Stats Row */}
                <div className="grid grid-cols-4 gap-4 mt-4 pt-4 border-t border-border/50">
                  <div>
                    <p className="text-xs text-muted-foreground">Model</p>
                    <p className="text-sm font-medium text-foreground mt-0.5">
                      {agent.model}
                    </p>
                  </div>
                  <div>
                    <p className="text-xs text-muted-foreground">Last Action</p>
                    <p className="text-sm font-medium text-foreground mt-0.5 flex items-center gap-1">
                      <Clock className="h-3 w-3 text-muted-foreground" />
                      {timeAgo(agent.lastActionTime)}
                    </p>
                  </div>
                  <div>
                    <p className="text-xs text-muted-foreground">Actions Today</p>
                    <p className="text-sm font-medium text-foreground mt-0.5 flex items-center gap-1">
                      <Zap className="h-3 w-3 text-primary" />
                      {agent.actionsToday}
                    </p>
                  </div>
                  <div>
                    <p className="text-xs text-muted-foreground">Autonomy</p>
                    <p className="text-sm font-medium text-foreground mt-0.5 flex items-center gap-1 capitalize">
                      <Settings className="h-3 w-3 text-muted-foreground" />
                      {agent.autonomyLevel}
                    </p>
                  </div>
                </div>

                {/* Expand button */}
                <Button
                  variant="ghost"
                  size="sm"
                  className="w-full mt-3 text-xs text-muted-foreground"
                  onClick={() => toggleExpanded(agent.id)}
                >
                  {expandedAgent === agent.id ? (
                    <>
                      Hide Decision Log <ChevronUp className="h-3 w-3 ml-1" />
                    </>
                  ) : (
                    <>
                      View Decision Log <ChevronDown className="h-3 w-3 ml-1" />
                    </>
                  )}
                </Button>
              </div>

              {/* Expanded Decision Log */}
              {expandedAgent === agent.id && (
                <div className="border-t border-border bg-muted/20 p-5">
                  <h4 className="text-sm font-semibold text-foreground mb-3">
                    Recent Decisions
                  </h4>
                  <div className="space-y-3">
                    {(recentDecisions[agent.id] || []).map((decision) => (
                      <div
                        key={decision.id}
                        className="rounded-lg border border-border/50 bg-card p-3"
                      >
                        <div className="flex items-center justify-between">
                          <Badge variant="secondary" className="text-[10px]">
                            {decision.action}
                          </Badge>
                          <span className="text-[10px] text-muted-foreground">
                            {timeAgo(decision.timestamp)}
                          </span>
                        </div>
                        <p className="text-xs text-muted-foreground mt-2 leading-relaxed">
                          {decision.detail}
                        </p>
                        {decision.impact && (
                          <p className="text-[10px] text-emerald-400 mt-1.5 font-medium">
                            {decision.impact}
                          </p>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
