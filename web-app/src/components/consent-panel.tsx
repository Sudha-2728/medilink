"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { useState } from "react";
import { z } from "zod";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { api, ApiError } from "@/lib/api-client";
import { useAuth } from "@/lib/auth";
import type { ConsentGrant } from "@/lib/types";

const SCOPE_OPTIONS = ["demographics", "conditions", "medications", "observations", "documents", "encounters"];

const schema = z.object({
  purpose: z.string().min(1, "Required"),
  scope: z.array(z.string()).min(1, "Select at least one scope"),
});

type ConsentForm = z.infer<typeof schema>;

export function ConsentPanel({ patientId }: { patientId: string }) {
  const { claims } = useAuth();
  const queryClient = useQueryClient();
  const queryKey = ["consents", patientId];
  const [serverError, setServerError] = useState<string | null>(null);

  const query = useQuery({
    queryKey,
    queryFn: () => api.get<ConsentGrant[]>("/consent/consents", { patient_id: patientId }),
  });

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<ConsentForm>({ resolver: zodResolver(schema), defaultValues: { purpose: "treatment", scope: [] } });

  const grant = useMutation({
    mutationFn: (data: ConsentForm) =>
      api.post("/consent/consents", {
        tenant_id: claims?.tenant_id,
        patient_id: patientId,
        purpose: data.purpose,
        scope: data.scope,
      }),
    onSuccess: () => {
      reset({ purpose: "treatment", scope: [] });
      setServerError(null);
      queryClient.invalidateQueries({ queryKey });
    },
    onError: (e) => setServerError(e instanceof ApiError ? e.message : "Failed to grant consent"),
  });

  const revoke = useMutation({
    mutationFn: (id: string) => api.post(`/consent/consents/${id}/revoke`, {}),
    onSuccess: () => queryClient.invalidateQueries({ queryKey }),
  });

  return (
    <div className="flex flex-col gap-4">
      <form onSubmit={handleSubmit((data) => grant.mutate(data))} className="rounded-md border border-border p-3">
        <div className="flex flex-wrap items-end gap-3">
          <div>
            <Label htmlFor="purpose">Purpose</Label>
            <Input id="purpose" className="w-40" {...register("purpose")} />
            {errors.purpose && <p className="text-xs text-destructive">{errors.purpose.message}</p>}
          </div>
          <Button type="submit" disabled={grant.isPending}>
            {grant.isPending ? "Granting…" : "Grant consent"}
          </Button>
        </div>
        <div className="mt-3">
          <Label>Scope</Label>
          <div className="flex flex-wrap gap-3">
            {SCOPE_OPTIONS.map((scope) => (
              <label key={scope} className="flex items-center gap-1.5 text-sm">
                <input type="checkbox" value={scope} {...register("scope")} />
                {scope}
              </label>
            ))}
          </div>
          {errors.scope && <p className="text-xs text-destructive">{errors.scope.message}</p>}
        </div>
        {serverError && <p className="mt-2 text-sm text-destructive">{serverError}</p>}
      </form>

      {query.isLoading && <p className="text-sm text-muted-foreground">Loading…</p>}
      <ul className="flex flex-col gap-2">
        {query.data?.map((c) => (
          <li key={c.id} className="flex items-center justify-between rounded-md border border-border p-3">
            <div>
              <p className="font-medium">
                {c.purpose} — {c.scope.join(", ")}
              </p>
              <p className="text-xs text-muted-foreground">
                Expires {new Date(c.expires_at).toLocaleDateString()}
                {c.revoked_at && ` — revoked ${new Date(c.revoked_at).toLocaleDateString()}`}
              </p>
            </div>
            <div className="flex items-center gap-2">
              <Badge tone={c.status === "active" ? "success" : c.status === "revoked" ? "destructive" : "default"}>{c.status}</Badge>
              {c.status === "active" && (
                <Button variant="outline" onClick={() => revoke.mutate(c.id)} disabled={revoke.isPending}>
                  Revoke
                </Button>
              )}
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}
