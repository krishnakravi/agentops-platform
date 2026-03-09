"use client";

import React, { useState, useEffect, useRef } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Activity } from "lucide-react";
import type { AgentActivity } from "@/lib/types";
import { timeAgo } from "@/lib/utils";

const MOCK_ACTIVITIES: AgentActivity[] = [
  {
    id: "1",
    agentId: "pricing-agent",
    agentName: "Pricing Agent",
    agentType: "pricing",
    action: "Price Adjustment",
    detail:
      "Adjusted Wireless Earbuds Pro price from $79.99 to $74.99 — reason: competitor undercut by 8% on Amazon",
    timestamp: new Date(Date.now() - 30000),
    impact: "+$2,340 projected weekly revenue",
  },
  {
    id: "2",
    agentId: "inventory-agent",
    agentName: "Inventory Agent",
    agentType: "inventory",
    action: "Reorder Alert",
    detail:
      "Triggered reorder for Smart Watch Ultra — stock at 23 units (below 30 threshold) on Shopify",
    timestamp: new Date(Date.now() - 120000),
  },
  {
    id: "3",
    agentId: "analytics-agent",
    agentName: "Analytics Agent",
    agentType: "analytics",
    action: "Trend Detection",
    detail:
      'Detected 34% increase in USB-C Hub demand on eBay — recommended increasing ad spend by 15%',
    timestamp: new Date(Date.now() - 300000),
    impact: "High confidence signal",
  },
  {
    id: "4",
    agentId: "safety-agent",
    agentName: "Safety Reviewer",
    agentType: "safety",
    action: "Review Complete",
    detail:
      "Approved Pricing Agent batch of 5 price changes — all within margin guardrails",
    timestamp: new Date(Date.now() - 480000),
  },
  {
    id: "5",
    agentId: "pricing-agent",
    agentName: "Pricing Agent",
    agentType: "pricing",
    action: "Price Adjustment",
    detail:
      "Adjusted Mechanical Keyboard price from $149.99 to $139.99 — reason: weekend sale optimization",
    timestamp: new Date(Date.now() - 600000),
    impact: "+$1,200 projected weekend revenue",
  },
  {
    id: "6",
    agentId: "inventory-agent",
    agentName: "Inventory Agent",
    agentType: "inventory",
    action: "Allocation Update",
    detail:
      "Reallocated 50 units of Laptop Stand from eBay to Amazon — higher demand velocity detected",
    timestamp: new Date(Date.now() - 900000),
  },
  {
    id: "7",
    agentId: "analytics-agent",
    agentName: "Analytics Agent",
    agentType: "analytics",
    action: "Report Generated",
    detail:
      "Weekly channel performance report ready — Shopify revenue up 12%, Amazon stable, eBay down 3%",
    timestamp: new Date(Date.now() - 1200000),
  },
  {
    id: "8",
    agentId: "pricing-agent",
    agentName: "Pricing Agent",
    agentType: "pricing",
    action: "Competitor Monitor",
    detail:
      "Detected new competitor listing for USB-C Hub at $24.99 — current price $34.99, evaluating response",
    timestamp: new Date(Date.now() - 1800000),
  },
];

const agentColors: Record<string, string> = {
  pricing: "text-emerald-400",
  inventory: "text-blue-400",
  analytics: "text-purple-400",
  safety: "text-amber-400",
};

export function AgentActivityFeed() {
  const [activities, setActivities] = useState<AgentActivity[]>(MOCK_ACTIVITIES);
  const feedRef = useRef<HTMLDivElement>(null);

  // Simulate real-time SSE updates
  useEffect(() => {
    const newActivities: AgentActivity[] = [
      {
        id: "new-1",
        agentId: "pricing-agent",
        agentName: "Pricing Agent",
        agentType: "pricing",
        action: "Dynamic Pricing",
        detail:
          "Applied time-based discount on Smart Watch Ultra — 5% off for next 4 hours to clear slow-moving stock",
        timestamp: new Date(),
        impact: "+$890 projected clearance revenue",
      },
      {
        id: "new-2",
        agentId: "inventory-agent",
        agentName: "Inventory Agent",
        agentType: "inventory",
        action: "Stock Sync",
        detail:
          "Synchronized inventory across all 3 channels — resolved 2 discrepancies in Wireless Earbuds Pro",
        timestamp: new Date(),
      },
    ];

    let index = 0;
    const interval = setInterval(() => {
      if (index < newActivities.length) {
        const newActivity = {
          ...newActivities[index],
          id: `sse-${Date.now()}`,
          timestamp: new Date(),
        };
        setActivities((prev) => [newActivity, ...prev].slice(0, 20));
        index++;
      } else {
        index = 0;
      }
    }, 8000);

    return () => clearInterval(interval);
  }, []);

  return (
    <Card className="h-full">
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <CardTitle className="flex items-center gap-2">
            <Activity className="h-4 w-4 text-primary" />
            Agent Activity Feed
          </CardTitle>
          <div className="flex items-center gap-1.5">
            <div className="h-2 w-2 rounded-full bg-emerald-400 animate-pulse" />
            <span className="text-xs text-muted-foreground">Live</span>
          </div>
        </div>
      </CardHeader>
      <CardContent>
        <div ref={feedRef} className="space-y-3 max-h-[400px] overflow-y-auto pr-2">
          {activities.map((activity) => (
            <div
              key={activity.id}
              className="flex gap-3 rounded-lg border border-border/50 bg-muted/30 p-3 transition-colors hover:bg-muted/50"
            >
              <div className="mt-0.5">
                <div
                  className={`h-2 w-2 rounded-full ${
                    activity.agentType === "pricing"
                      ? "bg-emerald-400"
                      : activity.agentType === "inventory"
                      ? "bg-blue-400"
                      : activity.agentType === "analytics"
                      ? "bg-purple-400"
                      : "bg-amber-400"
                  }`}
                />
              </div>
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 flex-wrap">
                  <span
                    className={`text-xs font-semibold ${
                      agentColors[activity.agentType]
                    }`}
                  >
                    {activity.agentName}
                  </span>
                  <Badge variant="secondary" className="text-[10px] px-1.5 py-0">
                    {activity.action}
                  </Badge>
                  <span className="text-[10px] text-muted-foreground ml-auto shrink-0">
                    {timeAgo(activity.timestamp)}
                  </span>
                </div>
                <p className="text-xs text-muted-foreground mt-1 leading-relaxed">
                  {activity.detail}
                </p>
                {activity.impact && (
                  <p className="text-[10px] text-emerald-400 mt-1 font-medium">
                    {activity.impact}
                  </p>
                )}
              </div>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}
