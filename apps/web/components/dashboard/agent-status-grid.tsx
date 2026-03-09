"use client";

import React from "react";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { DollarSign, Package, BarChart3, Shield } from "lucide-react";
import type { Agent } from "@/lib/types";
import { timeAgo } from "@/lib/utils";
import { useApi } from "@/lib/hooks";

const FALLBACK_AGENTS: Agent[] = [
  {
    id: "pricing-agent",
    name: "Pricing Agent",
    type: "pricing",
    status: "active",
    model: "Claude Sonnet 4",
    lastAction: "Adjusted Wireless Earbuds Pro price",
    lastActionTime: new Date(Date.now() - 30000),
    actionsToday: 47,
    actionsThisWeek: 312,
    enabled: true,
    autonomyLevel: "high",
    description: "Monitors competitor prices and optimizes product pricing across channels",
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
    description: "Manages multi-channel inventory allocation and reorder triggers",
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
    description: "Analyzes sales trends, detects anomalies, and generates insights",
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
    description: "Reviews and validates agent decisions against safety guardrails",
  },
];

const MODEL_MAP: Record<string, string> = {
  pricing: "Claude Sonnet 4",
  inventory: "Claude Sonnet 4",
  analytics: "Claude Haiku 4.5",
  safety: "Claude Opus 4",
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

interface APIAgentConfig {
  agent_type: string;
  enabled: boolean;
  autonomy_level: string;
  max_daily_actions: number;
}

export function AgentStatusGrid() {
  const { data: apiAgents } = useApi<APIAgentConfig[]>(
    "/api/agents",
    []
  );

  // Merge API data with fallback display data
  const agents = FALLBACK_AGENTS.map((fallback) => {
    const apiAgent = apiAgents?.find(
      (a) => a.agent_type === fallback.type
    );
    if (apiAgent) {
      return {
        ...fallback,
        enabled: apiAgent.enabled,
        status: apiAgent.enabled ? ("active" as const) : ("paused" as const),
        autonomyLevel: apiAgent.autonomy_level as Agent["autonomyLevel"],
        model: MODEL_MAP[fallback.type] || fallback.model,
      };
    }
    return fallback;
  });

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
      {agents.map((agent) => (
        <Card key={agent.id} className="group hover:border-primary/30 transition-colors">
          <CardContent className="p-4">
            <div className="flex items-start justify-between">
              <div className="flex items-center gap-3">
                <div
                  className={`flex h-10 w-10 items-center justify-center rounded-lg ${
                    agentAccentColors[agent.type]
                  }`}
                >
                  {agentIcons[agent.type]}
                </div>
                <div>
                  <h3 className="text-sm font-semibold text-foreground">
                    {agent.name}
                  </h3>
                  <p className="text-xs text-muted-foreground">{agent.model}</p>
                </div>
              </div>
              <Badge variant={agent.status as "active" | "idle" | "paused" | "error"}>
                {agent.status}
              </Badge>
            </div>

            <p className="text-xs text-muted-foreground mt-3 line-clamp-1">
              {agent.lastAction}
            </p>

            <div className="flex items-center justify-between mt-3 pt-3 border-t border-border/50">
              <div className="text-xs">
                <span className="text-foreground font-medium">{agent.actionsToday}</span>
                <span className="text-muted-foreground"> actions today</span>
              </div>
              <span className="text-[10px] text-muted-foreground">
                {timeAgo(agent.lastActionTime)}
              </span>
            </div>
          </CardContent>
        </Card>
      ))}
    </div>
  );
}

export { FALLBACK_AGENTS as MOCK_AGENTS };
