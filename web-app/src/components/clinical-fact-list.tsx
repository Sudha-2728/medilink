"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { ClinicalFactForm } from "@/components/forms/clinical-fact-form";
import { api, ApiError } from "@/lib/api-client";
import type { ClinicalFact } from "@/lib/types";

const ENDPOINT_BY_TYPE = {
  condition: "/clinical/conditions",
  medication: "/clinical/medications",
  observation: "/clinical/observations",
} as const;

export function ClinicalFactList({
  factType,
  patientId,
  purpose,
}: {
  factType: keyof typeof ENDPOINT_BY_TYPE;
  patientId: string;
  purpose: string;
}) {
  const queryClient = useQueryClient();
  const queryKey = [factType, patientId, purpose];

  const query = useQuery({
    queryKey,
    queryFn: () => api.get<ClinicalFact[]>(ENDPOINT_BY_TYPE[factType], { patient_id: patientId, purpose }),
  });

  const verify = useMutation({
    mutationFn: (id: string) => api.post(`${ENDPOINT_BY_TYPE[factType]}/${id}/verify`, {}),
    onSuccess: () => queryClient.invalidateQueries({ queryKey }),
  });

  return (
    <div className="flex flex-col gap-4">
      <ClinicalFactForm factType={factType} patientId={patientId} queryKey={queryKey} />

      {query.isLoading && <p className="text-sm text-muted-foreground">Loading…</p>}
      {query.isError && (
        <p className="text-sm text-destructive">
          {query.error instanceof ApiError ? query.error.message : "Failed to load — consent may not cover this scope yet."}
        </p>
      )}
      {query.data && query.data.length === 0 && <p className="text-sm text-muted-foreground">No records yet.</p>}

      <ul className="flex flex-col gap-2">
        {query.data?.map((fact) => (
          <li key={fact.id} className="flex items-center justify-between rounded-md border border-border p-3">
            <div>
              <p className="font-medium">
                {fact.display} <span className="text-muted-foreground">({fact.code})</span>
              </p>
              <div className="mt-1 flex items-center gap-2">
                <Badge tone={fact.source === "ai-extracted" ? "warning" : "success"}>{fact.source}</Badge>
                {fact.confidence_score !== null && (
                  <span className="text-xs text-muted-foreground">confidence {fact.confidence_score.toFixed(2)}</span>
                )}
                {fact.extracted_by_model && <span className="text-xs text-muted-foreground">via {fact.extracted_by_model}</span>}
              </div>
            </div>
            {fact.source === "ai-extracted" && (
              <Button variant="outline" onClick={() => verify.mutate(fact.id)} disabled={verify.isPending}>
                Verify
              </Button>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}
