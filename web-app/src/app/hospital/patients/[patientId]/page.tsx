"use client";

import { useQuery } from "@tanstack/react-query";
import { useState } from "react";

import { ClinicalFactList } from "@/components/clinical-fact-list";
import { ConsentPanel } from "@/components/consent-panel";
import { DocumentsPanel } from "@/components/documents-panel";
import { ExtractionJobsPanel } from "@/components/extraction-jobs-panel";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { api, ApiError } from "@/lib/api-client";
import type { Patient } from "@/lib/types";

export default function PatientDetailPage({ params }: { params: { patientId: string } }) {
  const { patientId } = params;
  const [purpose, setPurpose] = useState("treatment");

  const patientQuery = useQuery({
    queryKey: ["patient", patientId, purpose],
    queryFn: () => api.get<Patient>(`/clinical/patients/${patientId}`, { purpose }),
  });

  return (
    <div className="flex flex-col gap-6">
      <Card>
        <CardHeader>
          <CardTitle>
            {patientQuery.data ? `${patientQuery.data.given_name} ${patientQuery.data.family_name}` : "Patient record"}
          </CardTitle>
        </CardHeader>
        <CardContent className="flex flex-col gap-3">
          <p className="font-mono text-xs text-muted-foreground">{patientId}</p>
          {patientQuery.isError && (
            <p className="text-sm text-destructive">
              {patientQuery.error instanceof ApiError
                ? patientQuery.error.message
                : "Failed to load demographics — consent may not cover this yet."}
            </p>
          )}
          <div className="max-w-xs">
            <Label htmlFor="purpose">Purpose of access (used for every consent-gated request below)</Label>
            <Input id="purpose" value={purpose} onChange={(e) => setPurpose(e.target.value)} />
          </div>
        </CardContent>
      </Card>

      <Tabs defaultValue="conditions">
        <TabsList>
          <TabsTrigger value="conditions">Conditions</TabsTrigger>
          <TabsTrigger value="medications">Medications</TabsTrigger>
          <TabsTrigger value="observations">Observations</TabsTrigger>
          <TabsTrigger value="documents">Documents</TabsTrigger>
          <TabsTrigger value="consents">Consents</TabsTrigger>
          <TabsTrigger value="jobs">AI jobs</TabsTrigger>
        </TabsList>

        <TabsContent value="conditions">
          <ClinicalFactList factType="condition" patientId={patientId} purpose={purpose} />
        </TabsContent>
        <TabsContent value="medications">
          <ClinicalFactList factType="medication" patientId={patientId} purpose={purpose} />
        </TabsContent>
        <TabsContent value="observations">
          <ClinicalFactList factType="observation" patientId={patientId} purpose={purpose} />
        </TabsContent>
        <TabsContent value="documents">
          <DocumentsPanel patientId={patientId} purpose={purpose} />
        </TabsContent>
        <TabsContent value="consents">
          <ConsentPanel patientId={patientId} />
        </TabsContent>
        <TabsContent value="jobs">
          <ExtractionJobsPanel patientId={patientId} />
        </TabsContent>
      </Tabs>
    </div>
  );
}
