"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { useState } from "react";
import { z } from "zod";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { api, ApiError } from "@/lib/api-client";

const schema = z
  .object({
    code: z.string().min(1, "Required"),
    display: z.string().min(1, "Required"),
    source: z.enum(["clinician-verified", "ai-extracted"]),
    extracted_by_model: z.string().optional(),
  })
  .refine((data) => data.source !== "ai-extracted" || !!data.extracted_by_model, {
    message: "Required when source is ai-extracted",
    path: ["extracted_by_model"],
  });

type FactForm = z.infer<typeof schema>;

const ENDPOINT_BY_TYPE = {
  condition: "/clinical/conditions",
  medication: "/clinical/medications",
  observation: "/clinical/observations",
} as const;

export function ClinicalFactForm({
  factType,
  patientId,
  queryKey,
}: {
  factType: keyof typeof ENDPOINT_BY_TYPE;
  patientId: string;
  queryKey: unknown[];
}) {
  const queryClient = useQueryClient();
  const [serverError, setServerError] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    reset,
    watch,
    formState: { errors },
  } = useForm<FactForm>({ resolver: zodResolver(schema), defaultValues: { source: "clinician-verified" } });

  const source = watch("source");

  const create = useMutation({
    mutationFn: (data: FactForm) =>
      api.post(ENDPOINT_BY_TYPE[factType], {
        patient_id: patientId,
        code: data.code,
        display: data.display,
        source: data.source,
        extracted_by_model: data.source === "ai-extracted" ? data.extracted_by_model : undefined,
      }),
    onSuccess: () => {
      reset();
      setServerError(null);
      queryClient.invalidateQueries({ queryKey });
    },
    onError: (e) => setServerError(e instanceof ApiError ? e.message : "Failed to save"),
  });

  return (
    <form onSubmit={handleSubmit((data) => create.mutate(data))} className="flex flex-wrap items-end gap-2 rounded-md border border-border p-3">
      <div>
        <Label htmlFor={`${factType}-code`}>Code</Label>
        <Input id={`${factType}-code`} className="w-32" {...register("code")} />
        {errors.code && <p className="text-xs text-destructive">{errors.code.message}</p>}
      </div>
      <div>
        <Label htmlFor={`${factType}-display`}>Display</Label>
        <Input id={`${factType}-display`} className="w-56" {...register("display")} />
        {errors.display && <p className="text-xs text-destructive">{errors.display.message}</p>}
      </div>
      <div>
        <Label htmlFor={`${factType}-source`}>Source</Label>
        <select id={`${factType}-source`} className="h-10 rounded-md border border-border px-2 text-sm" {...register("source")}>
          <option value="clinician-verified">Clinician-entered</option>
          <option value="ai-extracted">AI-extracted</option>
        </select>
      </div>
      {source === "ai-extracted" && (
        <div>
          <Label htmlFor={`${factType}-model`}>Model</Label>
          <Input id={`${factType}-model`} className="w-40" {...register("extracted_by_model")} placeholder="gemini-2.5" />
          {errors.extracted_by_model && <p className="text-xs text-destructive">{errors.extracted_by_model.message}</p>}
        </div>
      )}
      {serverError && <p className="w-full text-sm text-destructive">{serverError}</p>}
      <Button type="submit" disabled={create.isPending}>
        {create.isPending ? "Saving…" : "Add"}
      </Button>
    </form>
  );
}
