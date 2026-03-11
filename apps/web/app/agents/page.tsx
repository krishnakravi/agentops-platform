"use client";

import React, { useState, useCallback } from "react";
import { Card, CardContent } from "@/components/ui/card";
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
  Play,
  AlertCircle,
} from "lucide-react";
import { useApi } from "@/lib/hooks";
import { agentsApi } from "@/lib/api";
import { timeAgo } from "@/lib/utils";

// --- Types matching backend schemas ---

interface AgentSummary {
  agent_type: string;
  enabled: boolean;
  autonomy_level: string;
  actions_today: number;
  actions_pending: number;
  last_action_at: string | null;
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

// --- Static display config ---

const agentMeta: Record<string, { name: string; model: string; description: string }> = {
  pricing: {
    name: "Pricing Agent",
    model: "Claude Sonnet 4",
    description:
      "Monitors competitor prices in real-time and optimizes product pricing across Shopify, Amazon, and eBay to maximize revenue while maintaining healthy margins.",
  },
  inventory: {
    name: "Inventory Agent",
    model: "Claude Sonnet 4",
    description:
      "Manages multi-channel inventory allocation, predicts demand, and automatically triggers reorders when stock levels reach thresholds.",
  },
  analytics: {
    name: "Analytics Agent",
    model: "Claude Haiku 4.5",
    description:
      "Analyzes sales trends across all channels, detects anomalies, identifies opportunities, and generates actionable insights for the merchant.",
  },
  safety: {
    name: "Safety Reviewer",
    model: "Claude Opus 4",
    description:
      "Reviews and validates decisions made by other agents against safety guardrails, margin thresholds, and merchant-defined rules before execution.",
  },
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

const riskColors: Record<string, string> = {
  low: "bg-emerald-500/10 text-emerald-400",
  medium: "bg-amber-500/10 text-amber-400",
  high: "bg-red-500/10 text-red-400",
};

const statusColors: Record<string, string> = {
  proposed: "bg-blue-500/10 text-blue-400",
  approved: "bg-emerald-500/10 text-emerald-400",
  executed: "bg-emerald-500/10 text-emerald-400",
  rejected: "bg-red-500/10 text-red-400",
};

// Fallback data when API is unavailable
const fallbackAgents: AgentSummary[] = [
  { agent_type: "pricing", enabled: true, autonomy_level: "high", actions_today: 0, actions_pending: 0, last_action_at: null },
  { agent_type: "inventory", enabled: true, autonomy_level: "medium", actions_today: 0, actions_pending: 0, last_action_at: null },
  { agent_type: "analytics", enabled: true, autonomy_level: "medium", actions_today: 0, actions_pending: 0, last_action_at: null },
  { agent_type: "safety", enabled: true, autonomy_level: "low", actions_today: 0, actions_pending: 0, last_action_at: null },
];

export default function AgentsPage() {
  const { data: agents, refetch } = useApi<AgentSummary[]>("/api/agents", fallbackAgents);
  const [expandedAgent, setExpandedAgent] = useState<string | null>(null);
  const [actions, setActions] = useState<Record<string, AgentAction[]>>({});
  const [loadingActions, setLoadingActions] = useState<Record<string, boolean>>({});
  const [toggling, setToggling] = useState<string | null>(null);
  const [runningAgent, setRunningAgent] = useState<string | null>(null);

  const agentList = agents || fallbackAgents;

  const handleToggle = useCallback(async (agentType: string, currentEnabled: boolean) => {
    setToggling(agentType);
    try {
      await agentsApi.toggle(agentType, !currentEnabled);
      refetch();
    } catch {
      // Silently fail — UI will show stale state
    } finally {
      setToggling(null);
    }
  }, [refetch]);

  const handleRunAgent = useCallback(async (taskType: string) => {
    setRunningAgent(taskType);
    try {
      await agentsApi.run(taskType);
      refetch();
    } catch {
      // Silently fail
    } finally {
      setRunningAgent(null);
    }
  }, [refetch]);

  const toggleExpanded = useCallback(async (agentType: string) => {
    if (expandedAgent === agentType) {
      setExpandedAgent(null);
      return;
    }
    setExpandedAgent(agentType);

    // Load actions for this agent if not already loaded
    if (!actions[agentType]) {
      setLoadingActions((prev) => ({ ...prev, [agentType]: true }));
      try {
        const result = await agentsApi.actions(agentType, 1, 10) as PaginatedActions;
        setActions((prev) => ({ ...prev, [agentType]: result.items }));
      } catch {
        setActions((prev) => ({ ...prev, [agentType]: [] }));
      } finally {
        setLoadingActions((prev) => ({ ...prev, [agentType]: false }));
      }
    }
  }, [expandedAgent, actions]);

  const handleApprove = useCallback(async (agentType: string, actionId: number) => {
    try {
      await agentsApi.approve(agentType, actionId);
      // Refresh actions for this agent
      const result = await agentsApi.actions(agentType, 1, 10) as PaginatedActions;
      setActions((prev) => ({ ...prev, [agentType]: result.items }));
      refetch();
    } catch {
      // Silently fail
    }
  }, [refetch]);

  const handleReject = useCallback(async (agentType: string, actionId: number) => {
    try {
      await agentsApi.reject(agentType, actionId);
      const result = await agentsApi.actions(agentType, 1, 10) as PaginatedActions;
      setActions((prev) => ({ ...prev, [agentType]: result.items }));
      refetch();
    } catch {
      // Silently fail
    }
  }, [refetch]);

  const activeCount = agentList.filter((a) => a.enabled).length;
  const pausedCount = agentList.filter((a) => !a.enabled).length;
  const pendingTotal = agentList.reduce((sum, a) => sum + a.actions_pending, 0);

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
            <span>{activeCount} Active</span>
          </div>
          <div className="flex items-center gap-2">
            <div className="h-2 w-2 rounded-full bg-slate-400" />
            <span>{pausedCount} Paused</span>
          </div>
          {pendingTotal > 0 && (
            <div className="flex items-center gap-2">
              <AlertCircle className="h-3.5 w-3.5 text-amber-400" />
              <span>{pendingTotal} Pending Approval</span>
            </div>
          )}
        </div>
      </div>

      {/* Run Agent Controls */}
      <Card>
        <CardContent className="p-4">
          <div className="flex items-center gap-3">
            <span className="text-sm font-medium text-foreground">Run Agent Cycle:</span>
            {["full_cycle", "pricing", "inventory", "analytics"].map((taskType) => (
              <Button
                key={taskType}
                size="sm"
                variant={taskType === "full_cycle" ? "default" : "outline"}
                disabled={runningAgent !== null}
                onClick={() => handleRunAgent(taskType)}
              >
                <Play className="h-3 w-3 mr-1" />
                {runningAgent === taskType ? "Running..." : taskType.replace("_", " ")}
              </Button>
            ))}
          </div>
        </CardContent>
      </Card>

      <div className="space-y-4">
        {agentList.map((agent) => {
          const meta = agentMeta[agent.agent_type] || {
            name: agent.agent_type,
            model: "Unknown",
            description: "",
          };

          return (
            <Card key={agent.agent_type} className="overflow-hidden">
              <CardContent className="p-0">
                {/* Agent Header */}
                <div className="p-5">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-4">
                      <div
                        className={`flex h-12 w-12 items-center justify-center rounded-xl ${
                          agentAccentColors[agent.agent_type] || "text-slate-400 bg-slate-400/10"
                        }`}
                      >
                        {agentIcons[agent.agent_type] || <Settings className="h-5 w-5" />}
                      </div>
                      <div>
                        <div className="flex items-center gap-3">
                          <h3 className="text-base font-semibold text-foreground">
                            {meta.name}
                          </h3>
                          <Badge variant={agent.enabled ? "active" : "paused"}>
                            {agent.enabled ? "active" : "paused"}
                          </Badge>
                          {agent.actions_pending > 0 && (
                            <Badge variant="secondary" className="text-amber-400 bg-amber-400/10">
                              {agent.actions_pending} pending
                            </Badge>
                          )}
                        </div>
                        <p className="text-sm text-muted-foreground mt-0.5">
                          {meta.description}
                        </p>
                      </div>
                    </div>
                    <div className="flex items-center gap-4">
                      <Switch
                        checked={agent.enabled}
                        disabled={toggling === agent.agent_type}
                        onCheckedChange={() => handleToggle(agent.agent_type, agent.enabled)}
                      />
                    </div>
                  </div>

                  {/* Stats Row */}
                  <div className="grid grid-cols-4 gap-4 mt-4 pt-4 border-t border-border/50">
                    <div>
                      <p className="text-xs text-muted-foreground">Model</p>
                      <p className="text-sm font-medium text-foreground mt-0.5">
                        {meta.model}
                      </p>
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground">Last Action</p>
                      <p className="text-sm font-medium text-foreground mt-0.5 flex items-center gap-1">
                        <Clock className="h-3 w-3 text-muted-foreground" />
                        {agent.last_action_at
                          ? timeAgo(new Date(agent.last_action_at))
                          : "No actions yet"}
                      </p>
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground">Actions Today</p>
                      <p className="text-sm font-medium text-foreground mt-0.5 flex items-center gap-1">
                        <Zap className="h-3 w-3 text-primary" />
                        {agent.actions_today}
                      </p>
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground">Autonomy</p>
                      <p className="text-sm font-medium text-foreground mt-0.5 flex items-center gap-1 capitalize">
                        <Settings className="h-3 w-3 text-muted-foreground" />
                        {agent.autonomy_level}
                      </p>
                    </div>
                  </div>

                  {/* Expand button */}
                  <Button
                    variant="ghost"
                    size="sm"
                    className="w-full mt-3 text-xs text-muted-foreground"
                    onClick={() => toggleExpanded(agent.agent_type)}
                  >
                    {expandedAgent === agent.agent_type ? (
                      <>
                        Hide Action Log <ChevronUp className="h-3 w-3 ml-1" />
                      </>
                    ) : (
                      <>
                        View Action Log <ChevronDown className="h-3 w-3 ml-1" />
                      </>
                    )}
                  </Button>
                </div>

                {/* Expanded Action Log */}
                {expandedAgent === agent.agent_type && (
                  <div className="border-t border-border bg-muted/20 p-5">
                    <h4 className="text-sm font-semibold text-foreground mb-3">
                      Recent Actions
                    </h4>
                    {loadingActions[agent.agent_type] ? (
                      <p className="text-xs text-muted-foreground">Loading actions...</p>
                    ) : (actions[agent.agent_type] || []).length === 0 ? (
                      <p className="text-xs text-muted-foreground">No actions recorded yet.</p>
                    ) : (
                      <div className="space-y-3">
                        {(actions[agent.agent_type] || []).map((action) => (
                          <div
                            key={action.id}
                            className="rounded-lg border border-border/50 bg-card p-3"
                          >
                            <div className="flex items-center justify-between">
                              <div className="flex items-center gap-2">
                                <Badge variant="secondary" className="text-[10px]">
                                  {action.action_type}
                                </Badge>
                                <Badge
                                  variant="secondary"
                                  className={`text-[10px] ${riskColors[action.risk_level] || ""}`}
                                >
                                  {action.risk_level}
                                </Badge>
                                <Badge
                                  variant="secondary"
                                  className={`text-[10px] ${statusColors[action.status] || ""}`}
                                >
                                  {action.status}
                                </Badge>
                              </div>
                              <span className="text-[10px] text-muted-foreground">
                                {timeAgo(new Date(action.created_at))}
                              </span>
                            </div>
                            <p className="text-xs text-muted-foreground mt-2 leading-relaxed">
                              {action.description}
                            </p>
                            {action.status === "proposed" && (
                              <div className="flex gap-2 mt-2">
                                <Button
                                  size="sm"
                                  variant="outline"
                                  className="h-6 text-[10px] text-emerald-400 border-emerald-400/30"
                                  onClick={() => handleApprove(agent.agent_type, action.id)}
                                >
                                  Approve
                                </Button>
                                <Button
                                  size="sm"
                                  variant="outline"
                                  className="h-6 text-[10px] text-red-400 border-red-400/30"
                                  onClick={() => handleReject(agent.agent_type, action.id)}
                                >
                                  Reject
                                </Button>
                              </div>
                            )}
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </CardContent>
            </Card>
          );
        })}
      </div>
    </div>
  );
}
