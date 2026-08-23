"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { api, ApiError } from "@/lib/api-client";
import type { TenantConfig } from "@/lib/types";

function ConfigEditor({ tenantId, config }: { tenantId: string; config: TenantConfig }) {
  const queryClient = useQueryClient();
  const [text, setText] = useState(JSON.stringify(config.config_value, null, 2));
  const [error, setError] = useState<string | null>(null);

  const save = useMutation({
    mutationFn: (value: Record<string, unknown>) =>
      api.put(`/tenant/tenants/${tenantId}/config`, { config_key: config.config_key, config_value: value }),
    onSuccess: () => {
      setError(null);
      queryClient.invalidateQueries({ queryKey: ["tenant-config", tenantId] });
    },
    onError: (e) => setError(e instanceof ApiError ? e.message : "Failed to save"),
  });

  return (
    <div className="rounded-md border border-border p-3">
      <Label>{config.config_key}</Label>
      <textarea
        className="h-32 w-full rounded-md border border-border p-2 font-mono text-xs"
        value={text}
        onChange={(e) => setText(e.target.value)}
      />
      {error && <p className="mt-1 text-sm text-destructive">{error}</p>}
      <Button
        className="mt-2"
        variant="outline"
        disabled={save.isPending}
        onClick={() => {
          try {
            const parsed = JSON.parse(text);
            save.mutate(parsed);
          } catch {
            setError("Invalid JSON");
          }
        }}
      >
        {save.isPending ? "Saving…" : "Save"}
      </Button>
    </div>
  );
}

export function TenantConfigPanel({ tenantId }: { tenantId: string }) {
  const query = useQuery({
    queryKey: ["tenant-config", tenantId],
    queryFn: () => api.get<TenantConfig[]>(`/tenant/tenants/${tenantId}/config`),
  });

  if (query.isLoading) return <p className="text-sm text-muted-foreground">Loading…</p>;
  if (query.isError) {
    return (
      <p className="text-sm text-destructive">{query.error instanceof ApiError ? query.error.message : "Failed to load config."}</p>
    );
  }

  return (
    <div className="grid gap-3 md:grid-cols-2">
      {query.data?.map((c) => (
        <ConfigEditor key={c.config_key} tenantId={tenantId} config={c} />
      ))}
    </div>
  );
}
