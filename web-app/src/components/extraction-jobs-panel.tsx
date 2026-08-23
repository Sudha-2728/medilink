"use client";

import { useQuery } from "@tanstack/react-query";

import { Badge } from "@/components/ui/badge";
import { api, ApiError } from "@/lib/api-client";

interface ExtractionJob {
  id: string;
  document_id: string;
  document_type: string;
  status: string;
  confidence_threshold_used: number | null;
  error: string | null;
  created_at: string;
  completed_at: string | null;
}

const TONE_BY_STATUS: Record<string, "default" | "success" | "warning" | "destructive"> = {
  completed: "success",
  needs_review: "warning",
  failed: "destructive",
};

export function ExtractionJobsPanel({ patientId }: { patientId: string }) {
  const query = useQuery({
    queryKey: ["jobs", patientId],
    queryFn: () => api.get<ExtractionJob[]>("/ai/jobs", { patient_id: patientId }),
  });

  if (query.isLoading) return <p className="text-sm text-muted-foreground">Loading…</p>;
  if (query.isError) {
    return (
      <p className="text-sm text-destructive">
        {query.error instanceof ApiError ? query.error.message : "Failed to load extraction jobs."}
      </p>
    );
  }
  if (!query.data || query.data.length === 0) {
    return <p className="text-sm text-muted-foreground">No AI extraction jobs for this patient yet.</p>;
  }

  return (
    <ul className="flex flex-col gap-2">
      {query.data.map((job) => (
        <li key={job.id} className="rounded-md border border-border p-3">
          <div className="flex items-center justify-between">
            <p className="font-medium">{job.document_type}</p>
            <Badge tone={TONE_BY_STATUS[job.status] ?? "default"}>{job.status}</Badge>
          </div>
          <p className="mt-1 text-xs text-muted-foreground">
            {new Date(job.created_at).toLocaleString()}
            {job.confidence_threshold_used !== null && ` — review threshold ${job.confidence_threshold_used}`}
          </p>
          {job.error && <p className="mt-1 text-xs text-destructive">{job.error}</p>}
        </li>
      ))}
    </ul>
  );
}
