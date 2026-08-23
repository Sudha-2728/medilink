"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { TenantConfigPanel } from "@/components/tenant-config-panel";
import { api, ApiError } from "@/lib/api-client";
import { addRecentTenant, getRecentTenants, type RecentTenant } from "@/lib/recent-tenants";
import type { Tenant } from "@/lib/types";

const createTenantSchema = z.object({
  name: z.string().min(1, "Required"),
  slug: z.string().regex(/^[a-z0-9-]+$/, "Lowercase letters, numbers, and hyphens only"),
});

type CreateTenantForm = z.infer<typeof createTenantSchema>;

export default function AdminHomePage() {
  const [recents, setRecents] = useState<RecentTenant[]>([]);
  const [selectedTenantId, setSelectedTenantId] = useState<string | null>(null);
  const [serverError, setServerError] = useState<string | null>(null);
  const [lookupId, setLookupId] = useState("");

  useEffect(() => setRecents(getRecentTenants()), []);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<CreateTenantForm>({ resolver: zodResolver(createTenantSchema) });

  const createTenant = useMutation({
    mutationFn: (data: CreateTenantForm) => api.post<Tenant>("/tenant/tenants", data),
    onSuccess: (tenant) => {
      addRecentTenant({ id: tenant.id, name: tenant.name });
      setRecents(getRecentTenants());
      setSelectedTenantId(tenant.id);
      reset();
      setServerError(null);
    },
    onError: (e) => setServerError(e instanceof ApiError ? e.message : "Failed to create tenant"),
  });

  return (
    <div className="flex flex-col gap-6">
      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Provision a hospital tenant</CardTitle>
            <CardDescription>Seeds default config (AI provider, consent defaults, feature flags, rate limits).</CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit((data) => createTenant.mutate(data))} className="flex flex-col gap-3">
              <div>
                <Label htmlFor="name">Hospital name</Label>
                <Input id="name" {...register("name")} />
                {errors.name && <p className="mt-1 text-sm text-destructive">{errors.name.message}</p>}
              </div>
              <div>
                <Label htmlFor="slug">Slug</Label>
                <Input id="slug" {...register("slug")} placeholder="sunrise-hospital" />
                {errors.slug && <p className="mt-1 text-sm text-destructive">{errors.slug.message}</p>}
              </div>
              {serverError && <p className="text-sm text-destructive">{serverError}</p>}
              <Button type="submit" disabled={createTenant.isPending}>
                {createTenant.isPending ? "Creating…" : "Create tenant"}
              </Button>
            </form>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Open a tenant</CardTitle>
            <CardDescription>tenant-service has no list-all endpoint yet — open by ID or pick a recent one below.</CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-4">
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (lookupId.trim()) setSelectedTenantId(lookupId.trim());
              }}
              className="flex gap-2"
            >
              <Input value={lookupId} onChange={(e) => setLookupId(e.target.value)} placeholder="Tenant UUID" />
              <Button type="submit">Open</Button>
            </form>
            {recents.length > 0 && (
              <ul className="flex flex-col gap-1">
                {recents.map((t) => (
                  <li key={t.id}>
                    <button className="text-sm text-primary hover:underline" onClick={() => setSelectedTenantId(t.id)}>
                      {t.name} — {t.id}
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>
      </div>

      {selectedTenantId && (
        <Card>
          <CardHeader>
            <CardTitle>Configuration</CardTitle>
            <CardDescription className="font-mono text-xs">{selectedTenantId}</CardDescription>
          </CardHeader>
          <CardContent>
            <TenantConfigPanel tenantId={selectedTenantId} />
          </CardContent>
        </Card>
      )}
    </div>
  );
}
