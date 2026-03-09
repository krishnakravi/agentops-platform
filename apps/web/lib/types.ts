export type AgentStatus = "active" | "idle" | "paused" | "error";
export type Channel = "shopify" | "amazon" | "ebay";
export type AlertSeverity = "critical" | "warning" | "info";
export type AutonomyLevel = "low" | "medium" | "high";

export interface KPIMetric {
  label: string;
  value: string;
  change: number;
  changeLabel: string;
  icon: string;
}

export interface Agent {
  id: string;
  name: string;
  type: "pricing" | "inventory" | "analytics" | "safety";
  status: AgentStatus;
  model: string;
  lastAction: string;
  lastActionTime: Date;
  actionsToday: number;
  actionsThisWeek: number;
  enabled: boolean;
  autonomyLevel: AutonomyLevel;
  description: string;
}

export interface AgentActivity {
  id: string;
  agentId: string;
  agentName: string;
  agentType: Agent["type"];
  action: string;
  detail: string;
  timestamp: Date;
  impact?: string;
}

export interface Product {
  id: string;
  name: string;
  sku: string;
  currentPrice: number;
  suggestedPrice: number | null;
  competitorPrices: { competitor: string; price: number }[];
  cost: number;
  margin: number;
  category: string;
  channels: Channel[];
  inventory: Record<Channel, number>;
  totalInventory: number;
  imageUrl?: string;
}

export interface PriceChange {
  id: string;
  productId: string;
  productName: string;
  currentPrice: number;
  suggestedPrice: number;
  reason: string;
  agentId: string;
  timestamp: Date;
  status: "pending" | "approved" | "rejected";
  estimatedImpact: string;
}

export interface InventoryAlert {
  id: string;
  productId: string;
  productName: string;
  channel: Channel;
  type: "low_stock" | "overstock" | "reorder";
  currentStock: number;
  threshold: number;
  recommendation: string;
  severity: AlertSeverity;
  timestamp: Date;
}

export interface Alert {
  id: string;
  title: string;
  message: string;
  severity: AlertSeverity;
  source: string;
  timestamp: Date;
  read: boolean;
  actionRequired: boolean;
}

export interface RevenueDataPoint {
  date: string;
  shopify: number;
  amazon: number;
  ebay: number;
  total: number;
}

export interface AnalyticsData {
  totalRevenue: number;
  totalCost: number;
  grossProfit: number;
  netProfit: number;
  salesByChannel: { channel: Channel; revenue: number; orders: number }[];
  conversionFunnel: { stage: string; count: number; rate: number }[];
  agentROI: {
    agentName: string;
    estimatedRevenueLift: number;
    costSavings: number;
    actionsCount: number;
  }[];
}

export interface Integration {
  id: string;
  name: string;
  type: "shopify" | "amazon" | "ebay" | "stripe" | "other";
  status: "connected" | "disconnected" | "error";
  lastSync: Date;
  icon: string;
}

export interface NotificationPreference {
  id: string;
  label: string;
  description: string;
  email: boolean;
  push: boolean;
  sms: boolean;
}

export interface APIKey {
  id: string;
  name: string;
  key: string;
  createdAt: Date;
  lastUsed: Date;
  status: "active" | "revoked";
}
