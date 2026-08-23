"use client";

import { useQuery } from "@tanstack/react-query";
import { useState } from "react";

import { ConsentPanel } from "@/components/consent-panel";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { api, ApiError } from "@/lib/api-client";
import { useAuth } from "@/lib/auth";
import type { Notification } from "@/lib/types";

export default function PatientHomePage() {
  const { claims } = useAuth();
  const [patientRecordId, setPatientRecordId] = useState("");

  const notificationsQuery = useQuery({
    queryKey: ["my-notifications", claims?.tenant_id, claims?.sub],
    queryFn: () => api.get<Notification[]>("/notification/notifications", { tenant_id: claims!.tenant_id, recipient_user_id: claims!.sub }),
    enabled: !!claims,
  });

  return (
    <div className="flex flex-col gap-6">
      <Card>
        <CardHeader>
          <CardTitle>Welcome</CardTitle>
          <CardDescription>
            Your longitudinal record lives across each hospital you&apos;ve visited — there is no single cross-hospital
            &quot;my records&quot; view yet (that&apos;s retrieval-service&apos;s future job). For now, enter a patient record ID a
            hospital gave you to manage consent for that record.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Label htmlFor="patient-record-id">Patient record ID</Label>
          <Input
            id="patient-record-id"
            value={patientRecordId}
            onChange={(e) => setPatientRecordId(e.target.value)}
            placeholder="uuid given to you by the hospital"
          />
        </CardContent>
      </Card>

      {patientRecordId && (
        <Card>
          <CardHeader>
            <CardTitle>Consent</CardTitle>
            <CardDescription>Grant or revoke which hospitals can access which parts of this record, and why.</CardDescription>
          </CardHeader>
          <CardContent>
            <ConsentPanel patientId={patientRecordId} />
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader>
          <CardTitle>Notifications</CardTitle>
        </CardHeader>
        <CardContent>
          {notificationsQuery.isLoading && <p className="text-sm text-muted-foreground">Loading…</p>}
          {notificationsQuery.isError && (
            <p className="text-sm text-destructive">
              {notificationsQuery.error instanceof ApiError ? notificationsQuery.error.message : "Failed to load notifications."}
            </p>
          )}
          {notificationsQuery.data?.length === 0 && <p className="text-sm text-muted-foreground">No notifications.</p>}
          <ul className="flex flex-col gap-2">
            {notificationsQuery.data?.map((n) => (
              <li key={n.id} className="rounded-md border border-border p-3">
                <p className="font-medium">{n.subject}</p>
                <p className="text-sm text-muted-foreground">{n.body}</p>
              </li>
            ))}
          </ul>
        </CardContent>
      </Card>
    </div>
  );
}
