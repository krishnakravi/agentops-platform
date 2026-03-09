"use client";

import React, { useState } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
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
} from "lucide-react";
import type { Integration, APIKey } from "@/lib/types";
import { timeAgo } from "@/lib/utils";

const integrations: Integration[] = [
  {
    id: "1",
    name: "Shopify",
    type: "shopify",
    status: "connected",
    lastSync: new Date(Date.now() - 300000),
    icon: "shopify",
  },
  {
    id: "2",
    name: "Amazon Seller Central",
    type: "amazon",
    status: "connected",
    lastSync: new Date(Date.now() - 600000),
    icon: "amazon",
  },
  {
    id: "3",
    name: "eBay",
    type: "ebay",
    status: "connected",
    lastSync: new Date(Date.now() - 1200000),
    icon: "ebay",
  },
  {
    id: "4",
    name: "Stripe",
    type: "stripe",
    status: "connected",
    lastSync: new Date(Date.now() - 1800000),
    icon: "stripe",
  },
];

const integrationIcons: Record<string, React.ReactNode> = {
  shopify: <ShoppingBag className="h-5 w-5" />,
  amazon: <Store className="h-5 w-5" />,
  ebay: <Store className="h-5 w-5" />,
  stripe: <CreditCard className="h-5 w-5" />,
};

interface AgentAutonomy {
  id: string;
  name: string;
  level: number; // 0 = low, 1 = medium, 2 = high
  description: string;
  maxPriceChange: number;
  autoApprove: boolean;
}

const initialAutonomySettings: AgentAutonomy[] = [
  {
    id: "pricing",
    name: "Pricing Agent",
    level: 2,
    description: "Controls how much the Pricing Agent can change prices without approval",
    maxPriceChange: 15,
    autoApprove: true,
  },
  {
    id: "inventory",
    name: "Inventory Agent",
    level: 1,
    description: "Controls reorder triggers and channel allocation decisions",
    maxPriceChange: 0,
    autoApprove: false,
  },
  {
    id: "analytics",
    name: "Analytics Agent",
    level: 1,
    description: "Controls report generation and recommendation frequency",
    maxPriceChange: 0,
    autoApprove: true,
  },
  {
    id: "safety",
    name: "Safety Reviewer",
    level: 0,
    description: "Controls safety guardrail strictness and override permissions",
    maxPriceChange: 0,
    autoApprove: false,
  },
];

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

const autonomyLabels = ["Low", "Medium", "High"];

export default function SettingsPage() {
  const [tab, setTab] = useState("integrations");
  const [autonomySettings, setAutonomySettings] = useState(initialAutonomySettings);
  const [notifications, setNotifications] = useState(initialNotifications);
  const [apiKeys, setApiKeys] = useState(initialApiKeys);
  const [visibleKeys, setVisibleKeys] = useState<Set<string>>(new Set());

  const updateAutonomy = (id: string, level: number) => {
    setAutonomySettings((prev) =>
      prev.map((a) => (a.id === id ? { ...a, level } : a))
    );
  };

  const toggleAutoApprove = (id: string) => {
    setAutonomySettings((prev) =>
      prev.map((a) => (a.id === id ? { ...a, autoApprove: !a.autoApprove } : a))
    );
  };

  const toggleNotification = (id: string, field: "email" | "push") => {
    setNotifications((prev) =>
      prev.map((n) => (n.id === id ? { ...n, [field]: !n[field] } : n))
    );
  };

  const toggleKeyVisibility = (id: string) => {
    setVisibleKeys((prev) => {
      const next = new Set(prev);
      if (next.has(id)) {
        next.delete(id);
      } else {
        next.add(id);
      }
      return next;
    });
  };

  const maskKey = (key: string) => {
    return key.substring(0, 12) + "..." + key.substring(key.length - 4);
  };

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

        <TabsContent value="integrations">
          <div className="space-y-4">
            {integrations.map((integration) => (
              <Card key={integration.id}>
                <CardContent className="p-5">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-4">
                      <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-muted text-muted-foreground">
                        {integrationIcons[integration.type]}
                      </div>
                      <div>
                        <h3 className="text-sm font-semibold text-foreground">
                          {integration.name}
                        </h3>
                        <div className="flex items-center gap-2 mt-1">
                          <Badge
                            variant={
                              integration.status === "connected"
                                ? "active"
                                : integration.status === "error"
                                ? "error"
                                : "paused"
                            }
                          >
                            {integration.status}
                          </Badge>
                          <span className="text-xs text-muted-foreground">
                            Last synced {timeAgo(integration.lastSync)}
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
        </TabsContent>

        <TabsContent value="autonomy">
          <div className="space-y-4">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Shield className="h-4 w-4 text-primary" />
                  Agent Autonomy Controls
                </CardTitle>
                <p className="text-sm text-muted-foreground mt-1">
                  Control how much freedom each agent has to make decisions without your approval.
                </p>
              </CardHeader>
              <CardContent className="space-y-6">
                {autonomySettings.map((agent) => (
                  <div
                    key={agent.id}
                    className="rounded-lg border border-border p-4"
                  >
                    <div className="flex items-center justify-between mb-3">
                      <div>
                        <h3 className="text-sm font-semibold text-foreground">
                          {agent.name}
                        </h3>
                        <p className="text-xs text-muted-foreground mt-0.5">
                          {agent.description}
                        </p>
                      </div>
                      <Badge
                        variant={
                          agent.level === 0
                            ? "secondary"
                            : agent.level === 1
                            ? "idle"
                            : "active"
                        }
                      >
                        {autonomyLabels[agent.level]}
                      </Badge>
                    </div>

                    <Slider
                      value={agent.level}
                      onChange={(value) => updateAutonomy(agent.id, value)}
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
                        checked={agent.autoApprove}
                        onCheckedChange={() => toggleAutoApprove(agent.id)}
                      />
                    </div>
                  </div>
                ))}
              </CardContent>
            </Card>
          </div>
        </TabsContent>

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
