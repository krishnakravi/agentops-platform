"use client";

import React from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { AlertTriangle, CheckCircle, Info, X } from "lucide-react";
import type { Alert } from "@/lib/types";
import { timeAgo } from "@/lib/utils";
import { useApi } from "@/lib/hooks";

const FALLBACK_ALERTS: Alert[] = [
  {
    id: "1",
    title: "Price Change Requires Approval",
    message:
      "Pricing Agent wants to reduce Mechanical Keyboard from $149.99 to $129.99 (13.3% decrease exceeds auto-approve threshold)",
    severity: "warning",
    source: "Pricing Agent",
    timestamp: new Date(Date.now() - 180000),
    read: false,
    actionRequired: true,
  },
  {
    id: "2",
    title: "Low Stock Alert",
    message:
      "Wireless Earbuds Pro has only 12 units remaining on Amazon. Reorder point is 25 units.",
    severity: "critical",
    source: "Inventory Agent",
    timestamp: new Date(Date.now() - 360000),
    read: false,
    actionRequired: true,
  },
  {
    id: "3",
    title: "Competitor Price Drop Detected",
    message:
      "Major competitor reduced USB-C Hub price by 22%. Current margin may be at risk if no action taken.",
    severity: "warning",
    source: "Pricing Agent",
    timestamp: new Date(Date.now() - 900000),
    read: false,
    actionRequired: false,
  },
  {
    id: "4",
    title: "Weekly Report Ready",
    message:
      "Your weekly performance report is ready. Revenue up 8.2% WoW across all channels.",
    severity: "info",
    source: "Analytics Agent",
    timestamp: new Date(Date.now() - 3600000),
    read: true,
    actionRequired: false,
  },
];

interface APIAlert {
  id: number;
  type: string;
  severity: string;
  title: string;
  message: string;
  acknowledged: boolean;
  created_at: string;
}

const AGENT_TYPE_SOURCE: Record<string, string> = {
  price_alert: "Pricing Agent",
  inventory_alert: "Inventory Agent",
  anomaly: "Analytics Agent",
  system: "System",
};

function mapAPIAlerts(apiAlerts: APIAlert[]): Alert[] {
  return apiAlerts.map((a) => ({
    id: String(a.id),
    title: a.title,
    message: a.message,
    severity: a.severity as Alert["severity"],
    source: AGENT_TYPE_SOURCE[a.type] || a.type,
    timestamp: new Date(a.created_at),
    read: a.acknowledged,
    actionRequired: a.severity === "critical" || a.severity === "warning",
  }));
}

const severityIcons = {
  critical: <AlertTriangle className="h-4 w-4 text-red-400" />,
  warning: <AlertTriangle className="h-4 w-4 text-amber-400" />,
  info: <Info className="h-4 w-4 text-blue-400" />,
};

export function AlertsPanel() {
  const { data: overview } = useApi<{ recent_alerts?: APIAlert[] }>(
    "/api/dashboard/overview",
    { recent_alerts: [] }
  );

  const [alerts, setAlerts] = React.useState<Alert[]>(FALLBACK_ALERTS);
  const [initialized, setInitialized] = React.useState(false);

  React.useEffect(() => {
    if (!initialized && overview?.recent_alerts && overview.recent_alerts.length > 0) {
      setAlerts(mapAPIAlerts(overview.recent_alerts));
      setInitialized(true);
    }
  }, [overview, initialized]);

  const dismissAlert = (id: string) => {
    setAlerts((prev) => prev.filter((a) => a.id !== id));
  };

  return (
    <Card className="h-full">
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <CardTitle className="flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 text-amber-400" />
            Alerts
            {alerts.filter((a) => !a.read).length > 0 && (
              <Badge variant="destructive" className="ml-1 text-[10px] px-1.5 py-0">
                {alerts.filter((a) => !a.read).length}
              </Badge>
            )}
          </CardTitle>
        </div>
      </CardHeader>
      <CardContent>
        <div className="space-y-3 max-h-[400px] overflow-y-auto pr-2">
          {alerts.map((alert) => (
            <div
              key={alert.id}
              className={`rounded-lg border p-3 transition-colors ${
                alert.read
                  ? "border-border/50 bg-muted/20"
                  : "border-border bg-muted/40"
              }`}
            >
              <div className="flex items-start justify-between gap-2">
                <div className="flex items-start gap-2">
                  <div className="mt-0.5">{severityIcons[alert.severity]}</div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <h4 className="text-xs font-semibold text-foreground">
                        {alert.title}
                      </h4>
                      <Badge
                        variant={alert.severity as "critical" | "warning" | "info"}
                        className="text-[10px] px-1.5 py-0"
                      >
                        {alert.severity}
                      </Badge>
                    </div>
                    <p className="text-xs text-muted-foreground mt-1 leading-relaxed">
                      {alert.message}
                    </p>
                    <div className="flex items-center gap-3 mt-2">
                      <span className="text-[10px] text-muted-foreground">
                        {alert.source}
                      </span>
                      <span className="text-[10px] text-muted-foreground">
                        {timeAgo(alert.timestamp)}
                      </span>
                    </div>
                    {alert.actionRequired && (
                      <div className="flex gap-2 mt-2">
                        <Button size="sm" className="h-6 text-[10px] px-2">
                          <CheckCircle className="h-3 w-3 mr-1" />
                          Approve
                        </Button>
                        <Button
                          size="sm"
                          variant="outline"
                          className="h-6 text-[10px] px-2"
                        >
                          Review
                        </Button>
                      </div>
                    )}
                  </div>
                </div>
                <button
                  onClick={() => dismissAlert(alert.id)}
                  className="text-muted-foreground hover:text-foreground transition-colors shrink-0 cursor-pointer"
                >
                  <X className="h-3 w-3" />
                </button>
              </div>
            </div>
          ))}
          {alerts.length === 0 && (
            <div className="flex flex-col items-center justify-center py-8 text-muted-foreground">
              <CheckCircle className="h-8 w-8 mb-2" />
              <p className="text-sm">All clear! No alerts.</p>
            </div>
          )}
        </div>
      </CardContent>
    </Card>
  );
}
