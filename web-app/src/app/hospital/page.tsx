"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { api, ApiError } from "@/lib/api-client";
import { addRecentPatient, getRecentPatients, type RecentPatient } from "@/lib/recent-patients";
import type { Patient } from "@/lib/types";

const createPatientSchema = z.object({
  identity_user_id: z.string().uuid("Must be a valid UUID (the patient's identity-service user id)"),
  given_name: z.string().min(1, "Required"),
  family_name: z.string().min(1, "Required"),
  birth_date: z.string().optional(),
  gender: z.string().optional(),
});

type CreatePatientForm = z.infer<typeof createPatientSchema>;

export default function HospitalHomePage() {
  const router = useRouter();
  const [recents, setRecents] = useState<RecentPatient[]>([]);
  const [jumpId, setJumpId] = useState("");
  const [serverError, setServerError] = useState<string | null>(null);

  useEffect(() => setRecents(getRecentPatients()), []);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<CreatePatientForm>({ resolver: zodResolver(createPatientSchema) });

  const createPatient = useMutation({
    mutationFn: (data: CreatePatientForm) =>
      api.post<Patient>("/clinical/patients", {
        ...data,
        birth_date: data.birth_date || null,
        gender: data.gender || null,
      }),
    onSuccess: (patient) => {
      addRecentPatient({ id: patient.id, name: `${patient.given_name} ${patient.family_name}` });
      reset();
      router.push(`/hospital/patients/${patient.id}`);
    },
    onError: (e) => setServerError(e instanceof ApiError ? e.message : "Failed to register patient"),
  });

  return (
    <div className="grid gap-6 md:grid-cols-2">
      <Card>
        <CardHeader>
          <CardTitle>Register a patient</CardTitle>
          <CardDescription>Creates this hospital&apos;s clinical record for a patient.</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit((data) => createPatient.mutate(data))} className="flex flex-col gap-3">
            <div>
              <Label htmlFor="identity_user_id">Identity user ID (from identity-service)</Label>
              <Input id="identity_user_id" {...register("identity_user_id")} placeholder="uuid" />
              {errors.identity_user_id && <p className="mt-1 text-sm text-destructive">{errors.identity_user_id.message}</p>}
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <Label htmlFor="given_name">Given name</Label>
                <Input id="given_name" {...register("given_name")} />
                {errors.given_name && <p className="mt-1 text-sm text-destructive">{errors.given_name.message}</p>}
              </div>
              <div>
                <Label htmlFor="family_name">Family name</Label>
                <Input id="family_name" {...register("family_name")} />
                {errors.family_name && <p className="mt-1 text-sm text-destructive">{errors.family_name.message}</p>}
              </div>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <Label htmlFor="birth_date">Birth date</Label>
                <Input id="birth_date" type="date" {...register("birth_date")} />
              </div>
              <div>
                <Label htmlFor="gender">Gender</Label>
                <Input id="gender" {...register("gender")} />
              </div>
            </div>
            {serverError && <p className="text-sm text-destructive">{serverError}</p>}
            <Button type="submit" disabled={createPatient.isPending}>
              {createPatient.isPending ? "Registering…" : "Register patient"}
            </Button>
          </form>
        </CardContent>
      </Card>

      <div className="flex flex-col gap-6">
        <Card>
          <CardHeader>
            <CardTitle>Open a patient record</CardTitle>
            <CardDescription>Enter a known patient record ID.</CardDescription>
          </CardHeader>
          <CardContent>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (jumpId.trim()) router.push(`/hospital/patients/${jumpId.trim()}`);
              }}
              className="flex gap-2"
            >
              <Input value={jumpId} onChange={(e) => setJumpId(e.target.value)} placeholder="Patient record UUID" />
              <Button type="submit">Open</Button>
            </form>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Recently visited (this browser)</CardTitle>
            <CardDescription>
              clinical-record-service has no tenant-wide patient directory yet — this list is local to your browser, not a shared
              roster.
            </CardDescription>
          </CardHeader>
          <CardContent>
            {recents.length === 0 ? (
              <p className="text-sm text-muted-foreground">No patients visited yet.</p>
            ) : (
              <ul className="flex flex-col gap-2">
                {recents.map((p) => (
                  <li key={p.id}>
                    <button
                      className="text-sm text-primary hover:underline"
                      onClick={() => router.push(`/hospital/patients/${p.id}`)}
                    >
                      {p.name} — {p.id}
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
