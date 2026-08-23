"use client";

import { useQuery } from "@tanstack/react-query";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { api, ApiError } from "@/lib/api-client";
import type { LimitCheck, UsageSummaryItem } from "@/lib/types";

export default function AdminBillingPage() {
  const [tenantId, setTenantId] = useState("");
  const [submittedTenantId, setSubmittedTenantId] = useState<string | null>(null);

  const summaryQuery = useQuery({
    queryKey: ["usage-summary", submittedTenantId],
    queryFn: () => api.get<UsageSummaryItem[]>("/billing/usage/summary", { tenant_id: submittedTenantId! }),
    enabled: !!submittedTenantId,
  });

  const limitQuery = useQuery({
    queryKey: ["usage-limit", submittedTenantId],
    queryFn: () => api.get<LimitCheck>("/billing/usage/check-limit", { tenant_id: submittedTenantId!, metric_type: "reports_processed" }),
    enabled: !!submittedTenantId,
  });

  return (
    <div className="flex flex-col gap-6">
      <Card>
        <CardHeader>
          <CardTitle>Usage & plan limits</CardTitle>
          <CardDescription>Reports-processed usage against the tenant&apos;s current plan tier.</CardDescription>
        </CardHeader>
        <CardContent>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              setSubmittedTenantId(tenantId.trim() || null);
            }}
            className="flex gap-2"
          >
            <Input value={tenantId} onChange={(e) => setTenantId(e.target.value)} placeholder="Tenant UUID" />
            <Button type="submit">Load</Button>
          </form>
        </CardContent>
      </Card>

      {submittedTenantId && (
        <div className="grid gap-6 md:grid-cols-2">
          <Card>
            <CardHeader>
              <CardTitle>Usage this month</CardTitle>
            </CardHeader>
            <CardContent>
              {summaryQuery.isLoading && <p className="text-sm text-muted-foreground">Loading…</p>}
              {summaryQuery.isError && (
                <p className="text-sm text-destructive">
                  {summaryQuery.error instanceof ApiError ? summaryQuery.error.message : "Failed to load usage."}
                </p>
              )}
              {summaryQuery.data?.length === 0 && <p className="text-sm text-muted-foreground">No usage recorded yet.</p>}
              <ul className="flex flex-col gap-1">
                {summaryQuery.data?.map((item) => (
                  <li key={item.metric_type} className="flex justify-between text-sm">
                    <span>{item.metric_type}</span>
                    <span className="font-medium">{item.total}</span>
                  </li>
                ))}
              </ul>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Reports-processed limit</CardTitle>
            </CardHeader>
            <CardContent>
              {limitQuery.isLoading && <p className="text-sm text-muted-foreground">Loading…</p>}
              {limitQuery.data && (
                <div className="flex flex-col gap-1 text-sm">
                  <p>
                    Plan: <span className="font-medium">{limitQuery.data.plan_tier}</span>
                  </p>
                  <p>
                    Usage: <span className="font-medium">{limitQuery.data.current_usage}</span> /{" "}
                    {limitQuery.data.limit ?? "unlimited"}
                  </p>
                  <p className={limitQuery.data.allowed ? "text-green-700" : "text-destructive"}>
                    {limitQuery.data.allowed ? "Within limit" : "Limit exceeded"}
                  </p>
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}
