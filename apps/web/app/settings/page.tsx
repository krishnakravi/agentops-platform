"use client";

import React, { useState, useCallback } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Switch } from "@/components/ui/switch";
import { Slider } from "@/components/ui/slider";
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
  ShoppingBag,
  Store,
  CreditCard,
  Link2,
  RefreshCw,
  Copy,
  Eye,
  EyeOff,
  Plus,
  Trash2,
  Bot,
  Shield,
  Bell,
  Key,
  Loader2,
  Save,
} from "lucide-react";
import type { APIKey } from "@/lib/types";
import { timeAgo } from "@/lib/utils";
import { useApi, useMutation } from "@/lib/hooks";
import { settingsApi } from "@/lib/api";

// --- Types matching backend response shapes ---

interface IntegrationItem {
  id: number;
  provider: string;
  status: string;
  last_sync: string | null;
  config_json: string | null;
}

interface AutonomyAgent {
  agent_type: string;
  enabled: boolean;
  autonomy_level: string;
  max_price_change_pct: number;
  max_daily_actions: number;
}

interface AutonomyResponse {
  agents: AutonomyAgent[];
}

// --- Display name and icon maps ---

const providerDisplayNames: Record<string, string> = {
  shopify: "Shopify",
  amazon: "Amazon Seller Central",
  ebay: "eBay",
  stripe: "Stripe",
};

const integrationIcons: Record<string, React.ReactNode> = {
  shopify: <ShoppingBag className="h-5 w-5" />,
  amazon: <Store className="h-5 w-5" />,
  ebay: <Store className="h-5 w-5" />,
  stripe: <CreditCard className="h-5 w-5" />,
};

const agentTypeDisplayNames: Record<string, string> = {
  pricing: "Pricing Agent",
  inventory: "Inventory Agent",
  analytics: "Analytics Agent",
  safety: "Safety Reviewer",
};

const agentTypeDescriptions: Record<string, string> = {
  pricing: "Controls how much the Pricing Agent can change prices without approval",
  inventory: "Controls reorder triggers and channel allocation decisions",
  analytics: "Controls report generation and recommendation frequency",
  safety: "Controls safety guardrail strictness and override permissions",
};

const autonomyLabels = ["Low", "Medium", "High"];

function autonomyLevelToNumeric(level: string): number {
  if (level === "high") return 2;
  if (level === "medium") return 1;
  return 0;
}

function numericToAutonomyLevel(value: number): string {
  if (value === 2) return "high";
  if (value === 1) return "medium";
  return "low";
}

// --- Fallback data for graceful degradation ---

const fallbackIntegrations: IntegrationItem[] = [
  { id: 1, provider: "shopify", status: "connected", last_sync: new Date(Date.now() - 300000).toISOString(), config_json: null },
  { id: 2, provider: "amazon", status: "connected", last_sync: new Date(Date.now() - 600000).toISOString(), config_json: null },
  { id: 3, provider: "ebay", status: "connected", last_sync: new Date(Date.now() - 1200000).toISOString(), config_json: null },
  { id: 4, provider: "stripe", status: "connected", last_sync: new Date(Date.now() - 1800000).toISOString(), config_json: null },
];

const fallbackAutonomy: AutonomyAgent[] = [
  { agent_type: "pricing", enabled: true, autonomy_level: "high", max_price_change_pct: 15, max_daily_actions: 50 },
  { agent_type: "inventory", enabled: true, autonomy_level: "medium", max_price_change_pct: 0, max_daily_actions: 50 },
  { agent_type: "analytics", enabled: true, autonomy_level: "medium", max_price_change_pct: 0, max_daily_actions: 50 },
  { agent_type: "safety", enabled: true, autonomy_level: "low", max_price_change_pct: 0, max_daily_actions: 50 },
];

// --- Notifications (local state only, no backend) ---

interface NotifPref {
  id: string;
  label: string;
  description: string;
  email: boolean;
  push: boolean;
}

const initialNotifications: NotifPref[] = [
  {
    id: "price-changes",
    label: "Price Change Alerts",
    description: "When an agent changes or suggests a price change",
    email: true,
    push: true,
  },
  {
    id: "low-stock",
    label: "Low Stock Alerts",
    description: "When inventory drops below reorder threshold",
    email: true,
    push: true,
  },
  {
    id: "agent-errors",
    label: "Agent Error Alerts",
    description: "When an agent encounters an error or is paused",
    email: true,
    push: true,
  },
  {
    id: "reports",
    label: "Weekly Reports",
    description: "Weekly performance summary from Analytics Agent",
    email: true,
    push: false,
  },
  {
    id: "competitor",
    label: "Competitor Alerts",
    description: "When significant competitor price changes are detected",
    email: false,
    push: true,
  },
];

// --- API Keys (local state only, no backend) ---

const initialApiKeys: APIKey[] = [
  {
    id: "1",
    name: "Production API Key",
    key: "ao_prod_sk_7f3a9b2c4d5e6f1a8b9c0d1e2f3a4b5c",
    createdAt: new Date("2025-11-15"),
    lastUsed: new Date(Date.now() - 3600000),
    status: "active",
  },
  {
    id: "2",
    name: "Staging API Key",
    key: "ao_stg_sk_1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d",
    createdAt: new Date("2026-01-20"),
    lastUsed: new Date(Date.now() - 86400000),
    status: "active",
  },
  {
    id: "3",
    name: "Legacy Integration Key",
    key: "ao_leg_sk_9z8y7x6w5v4u3t2s1r0q9p8o7n6m5l4k",
    createdAt: new Date("2025-08-01"),
    lastUsed: new Date("2025-12-01"),
    status: "revoked",
  },
];

// --- Badge variant helper ---

function integrationBadgeVariant(status: string): "active" | "error" | "paused" {
  if (status === "active" || status === "connected") return "active";
  if (status === "error") return "error";
  return "paused";
}

function autonomyBadgeVariant(level: number): "secondary" | "idle" | "active" {
  if (level === 0) return "secondary";
  if (level === 1) return "idle";
  return "active";
}

// --- Component ---

export default function SettingsPage() {
  const [tab, setTab] = useState("integrations");

  // API-backed state: Integrations
  const {
    data: integrationsData,
    loading: integrationsLoading,
  } = useApi<IntegrationItem[]>("/api/settings/integrations", fallbackIntegrations);

  // API-backed state: Autonomy
  const {
    data: autonomyData,
    loading: autonomyLoading,
  } = useApi<AutonomyResponse>("/api/settings/autonomy", { agents: fallbackAutonomy });

  // Local override state for autonomy edits (initialized from API data)
  const [autonomyOverrides, setAutonomyOverrides] = useState<
    Record<string, { level: number; autoApprove: boolean }>
  >({});

  const [autonomySaved, setAutonomySaved] = useState(false);

  // Mutation for saving autonomy changes
  const { mutate: saveAutonomy, loading: savingAutonomy } = useMutation(
    useCallback(
      async (agentType: string, autonomyLevel: string, maxPriceChangePct: number, maxDailyActions: number) => {
        return settingsApi.updateAutonomy({
          agent_type: agentType,
          autonomy_level: autonomyLevel,
          max_price_change_pct: maxPriceChangePct,
          max_daily_actions: maxDailyActions,
        });
      },
      []
    )
  );

  // Local state: Notifications (no backend)
  const [notifications, setNotifications] = useState(initialNotifications);

  // Local state: API Keys (no backend)
  const [apiKeys] = useState(initialApiKeys);
  const [visibleKeys, setVisibleKeys] = useState<Set<string>>(new Set());

  // Derive the integrations list from API data
  const integrations = integrationsData ?? fallbackIntegrations;

  // Derive the autonomy agents list, applying any local overrides
  const autonomyAgents: AutonomyAgent[] = (autonomyData?.agents ?? fallbackAutonomy);

  function getAutonomyLevel(agent: AutonomyAgent): number {
    const override = autonomyOverrides[agent.agent_type];
    if (override) return override.level;
    return autonomyLevelToNumeric(agent.autonomy_level);
  }

  function getAutoApprove(agent: AutonomyAgent): boolean {
    const override = autonomyOverrides[agent.agent_type];
    if (override) return override.autoApprove;
    return agent.enabled;
  }

  const updateAutonomyLevel = useCallback((agentType: string, level: number, currentAgent: AutonomyAgent) => {
    setAutonomySaved(false);
    setAutonomyOverrides((prev) => ({
      ...prev,
      [agentType]: {
        level,
        autoApprove: prev[agentType]?.autoApprove ?? currentAgent.enabled,
      },
    }));
  }, []);

  const toggleAutoApprove = useCallback((agentType: string, currentAgent: AutonomyAgent) => {
    setAutonomySaved(false);
    setAutonomyOverrides((prev) => {
      const current = prev[agentType];
      return {
        ...prev,
        [agentType]: {
          level: current?.level ?? autonomyLevelToNumeric(currentAgent.autonomy_level),
          autoApprove: !(current?.autoApprove ?? currentAgent.enabled),
        },
      };
    });
  }, []);

  const handleSaveAutonomy = useCallback(async () => {
    const agents = autonomyData?.agents ?? fallbackAutonomy;
    for (const agent of agents) {
      const override = autonomyOverrides[agent.agent_type];
      if (!override) continue;

      const autonomyLevel = numericToAutonomyLevel(override.level);
      await saveAutonomy(
        agent.agent_type,
        autonomyLevel,
        agent.max_price_change_pct,
        agent.max_daily_actions
      );
    }
    setAutonomySaved(true);
    setTimeout(() => setAutonomySaved(false), 3000);
  }, [autonomyData, autonomyOverrides, saveAutonomy]);

  const toggleNotification = useCallback((id: string, field: "email" | "push") => {
    setNotifications((prev) =>
      prev.map((n) => (n.id === id ? { ...n, [field]: !n[field] } : n))
    );
  }, []);

  const toggleKeyVisibility = useCallback((id: string) => {
    setVisibleKeys((prev) => {
      const next = new Set(prev);
      if (next.has(id)) {
        next.delete(id);
      } else {
        next.add(id);
      }
      return next;
    });
  }, []);

  function maskKey(key: string): string {
    return key.substring(0, 12) + "..." + key.substring(key.length - 4);
  }

  const hasAutonomyChanges = Object.keys(autonomyOverrides).length > 0;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-foreground">Settings</h1>
        <p className="text-sm text-muted-foreground mt-1">
          Manage integrations, agent behavior, and account preferences
        </p>
      </div>

      <Tabs value={tab} onValueChange={setTab}>
        <TabsList>
          <TabsTrigger value="integrations">
            <Link2 className="h-4 w-4 mr-1.5" />
            Integrations
          </TabsTrigger>
          <TabsTrigger value="autonomy">
            <Bot className="h-4 w-4 mr-1.5" />
            Agent Autonomy
          </TabsTrigger>
          <TabsTrigger value="notifications">
            <Bell className="h-4 w-4 mr-1.5" />
            Notifications
          </TabsTrigger>
          <TabsTrigger value="api-keys">
            <Key className="h-4 w-4 mr-1.5" />
            API Keys
          </TabsTrigger>
        </TabsList>

        {/* ==================== Integrations Tab ==================== */}
        <TabsContent value="integrations">
          {integrationsLoading ? (
            <div className="flex items-center justify-center py-12">
              <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
              <span className="ml-2 text-sm text-muted-foreground">Loading integrations...</span>
            </div>
          ) : (
            <div className="space-y-4">
              {integrations.map((integration) => (
                <Card key={integration.id}>
                  <CardContent className="p-5">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-4">
                        <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-muted text-muted-foreground">
                          {integrationIcons[integration.provider] ?? <Link2 className="h-5 w-5" />}
                        </div>
                        <div>
                          <h3 className="text-sm font-semibold text-foreground">
                            {providerDisplayNames[integration.provider] ?? integration.provider}
                          </h3>
                          <div className="flex items-center gap-2 mt-1">
                            <Badge variant={integrationBadgeVariant(integration.status)}>
                              {integration.status}
                            </Badge>
                            <span className="text-xs text-muted-foreground">
                              {integration.last_sync
                                ? `Last synced ${timeAgo(new Date(integration.last_sync))}`
                                : "Never synced"}
                            </span>
                          </div>
                        </div>
                      </div>
                      <div className="flex items-center gap-2">
                        <Button variant="outline" size="sm">
                          <RefreshCw className="h-4 w-4 mr-1" />
                          Sync Now
                        </Button>
                        <Button variant="ghost" size="sm">
                          Configure
                        </Button>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              ))}
              <Button variant="outline" className="w-full border-dashed">
                <Plus className="h-4 w-4 mr-2" />
                Add Integration
              </Button>
            </div>
          )}
        </TabsContent>

        {/* ==================== Autonomy Tab ==================== */}
        <TabsContent value="autonomy">
          {autonomyLoading ? (
            <div className="flex items-center justify-center py-12">
              <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
              <span className="ml-2 text-sm text-muted-foreground">Loading autonomy settings...</span>
            </div>
          ) : (
            <div className="space-y-4">
              <Card>
                <CardHeader>
                  <div className="flex items-center justify-between">
                    <div>
                      <CardTitle className="flex items-center gap-2">
                        <Shield className="h-4 w-4 text-primary" />
                        Agent Autonomy Controls
                      </CardTitle>
                      <p className="text-sm text-muted-foreground mt-1">
                        Control how much freedom each agent has to make decisions without your approval.
                      </p>
                    </div>
                    <Button
                      size="sm"
                      disabled={!hasAutonomyChanges || savingAutonomy}
                      onClick={handleSaveAutonomy}
                    >
                      {savingAutonomy ? (
                        <Loader2 className="h-4 w-4 mr-1 animate-spin" />
                      ) : (
                        <Save className="h-4 w-4 mr-1" />
                      )}
                      {autonomySaved ? "Saved" : "Save Changes"}
                    </Button>
                  </div>
                </CardHeader>
                <CardContent className="space-y-6">
                  {autonomyAgents.map((agent) => {
                    const level = getAutonomyLevel(agent);
                    const autoApprove = getAutoApprove(agent);
                    const displayName = agentTypeDisplayNames[agent.agent_type] ?? agent.agent_type;
                    const description = agentTypeDescriptions[agent.agent_type] ?? "";

                    return (
                      <div
                        key={agent.agent_type}
                        className="rounded-lg border border-border p-4"
                      >
                        <div className="flex items-center justify-between mb-3">
                          <div>
                            <h3 className="text-sm font-semibold text-foreground">
                              {displayName}
                            </h3>
                            <p className="text-xs text-muted-foreground mt-0.5">
                              {description}
                            </p>
                          </div>
                          <Badge variant={autonomyBadgeVariant(level)}>
                            {autonomyLabels[level]}
                          </Badge>
                        </div>

                        <Slider
                          value={level}
                          onChange={(value) => updateAutonomyLevel(agent.agent_type, value, agent)}
                          min={0}
                          max={2}
                          step={1}
                          labels={autonomyLabels}
                        />

                        <div className="flex items-center justify-between mt-4 pt-3 border-t border-border/50">
                          <div>
                            <p className="text-xs font-medium text-foreground">
                              Auto-approve decisions
                            </p>
                            <p className="text-[10px] text-muted-foreground">
                              Allow agent to execute without manual review
                            </p>
                          </div>
                          <Switch
                            checked={autoApprove}
                            onCheckedChange={() => toggleAutoApprove(agent.agent_type, agent)}
                          />
                        </div>
                      </div>
                    );
                  })}
                </CardContent>
              </Card>
            </div>
          )}
        </TabsContent>

        {/* ==================== Notifications Tab (local state only) ==================== */}
        <TabsContent value="notifications">
          <Card>
            <CardHeader>
              <CardTitle>Notification Preferences</CardTitle>
              <p className="text-sm text-muted-foreground mt-1">
                Choose how you want to be notified about agent actions and alerts.
              </p>
            </CardHeader>
            <CardContent className="p-0">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Notification</TableHead>
                    <TableHead className="text-center w-24">Email</TableHead>
                    <TableHead className="text-center w-24">Push</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {notifications.map((notif) => (
                    <TableRow key={notif.id}>
                      <TableCell>
                        <div>
                          <p className="font-medium text-sm">{notif.label}</p>
                          <p className="text-xs text-muted-foreground">
                            {notif.description}
                          </p>
                        </div>
                      </TableCell>
                      <TableCell className="text-center">
                        <div className="flex justify-center">
                          <Switch
                            checked={notif.email}
                            onCheckedChange={() =>
                              toggleNotification(notif.id, "email")
                            }
                          />
                        </div>
                      </TableCell>
                      <TableCell className="text-center">
                        <div className="flex justify-center">
                          <Switch
                            checked={notif.push}
                            onCheckedChange={() =>
                              toggleNotification(notif.id, "push")
                            }
                          />
                        </div>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </TabsContent>

        {/* ==================== API Keys Tab (local state only) ==================== */}
        <TabsContent value="api-keys">
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle>API Keys</CardTitle>
                  <p className="text-sm text-muted-foreground mt-1">
                    Manage API keys for external integrations and custom tooling.
                  </p>
                </div>
                <Button size="sm">
                  <Plus className="h-4 w-4 mr-1" />
                  Generate New Key
                </Button>
              </div>
            </CardHeader>
            <CardContent className="p-0">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Name</TableHead>
                    <TableHead>Key</TableHead>
                    <TableHead>Created</TableHead>
                    <TableHead>Last Used</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead className="text-right">Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {apiKeys.map((apiKey) => (
                    <TableRow key={apiKey.id}>
                      <TableCell className="font-medium">
                        {apiKey.name}
                      </TableCell>
                      <TableCell>
                        <code className="text-xs bg-muted px-2 py-1 rounded">
                          {visibleKeys.has(apiKey.id)
                            ? apiKey.key
                            : maskKey(apiKey.key)}
                        </code>
                      </TableCell>
                      <TableCell className="text-xs text-muted-foreground">
                        {apiKey.createdAt.toLocaleDateString()}
                      </TableCell>
                      <TableCell className="text-xs text-muted-foreground">
                        {timeAgo(apiKey.lastUsed)}
                      </TableCell>
                      <TableCell>
                        <Badge
                          variant={
                            apiKey.status === "active" ? "active" : "error"
                          }
                        >
                          {apiKey.status}
                        </Badge>
                      </TableCell>
                      <TableCell className="text-right">
                        <div className="flex items-center justify-end gap-1">
                          <Button
                            variant="ghost"
                            size="icon"
                            className="h-8 w-8"
                            onClick={() => toggleKeyVisibility(apiKey.id)}
                          >
                            {visibleKeys.has(apiKey.id) ? (
                              <EyeOff className="h-4 w-4" />
                            ) : (
                              <Eye className="h-4 w-4" />
                            )}
                          </Button>
                          <Button
                            variant="ghost"
                            size="icon"
                            className="h-8 w-8"
                            onClick={() =>
                              navigator.clipboard.writeText(apiKey.key)
                            }
                          >
                            <Copy className="h-4 w-4" />
                          </Button>
                          {apiKey.status === "active" && (
                            <Button
                              variant="ghost"
                              size="icon"
                              className="h-8 w-8 text-destructive hover:text-destructive"
                            >
                              <Trash2 className="h-4 w-4" />
                            </Button>
                          )}
                        </div>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}
