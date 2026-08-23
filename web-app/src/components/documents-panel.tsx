"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { api, ApiError } from "@/lib/api-client";
import type { DocumentRecord } from "@/lib/types";

const GATEWAY_URL = process.env.NEXT_PUBLIC_API_GATEWAY_URL ?? "http://localhost:8000";

export function DocumentsPanel({ patientId, purpose }: { patientId: string; purpose: string }) {
  const queryClient = useQueryClient();
  const queryKey = ["documents", patientId, purpose];
  const [documentType, setDocumentType] = useState("clinical_note");
  const [serverError, setServerError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const query = useQuery({
    queryKey,
    queryFn: () => api.get<DocumentRecord[]>("/document/documents", { patient_id: patientId, purpose }),
  });

  const upload = useMutation({
    mutationFn: async (file: File) => {
      const form = new FormData();
      form.append("patient_id", patientId);
      form.append("document_type", documentType);
      form.append("file", file);
      return api.postForm<DocumentRecord>("/document/documents", form);
    },
    onSuccess: () => {
      setServerError(null);
      if (fileInputRef.current) fileInputRef.current.value = "";
      queryClient.invalidateQueries({ queryKey });
    },
    onError: (e) => setServerError(e instanceof ApiError ? e.message : "Upload failed"),
  });

  async function handleDownload(doc: DocumentRecord) {
    const token = window.localStorage.getItem("medilink_token");
    const url = new URL(`${GATEWAY_URL}/document/documents/${doc.id}/download`);
    url.searchParams.set("purpose", purpose);
    const resp = await fetch(url.toString(), { headers: token ? { Authorization: `Bearer ${token}` } : {} });
    if (!resp.ok) {
      setServerError("Download failed — consent may not cover this scope.");
      return;
    }
    const blob = await resp.blob();
    const objectUrl = window.URL.createObjectURL(blob);
    const a = window.document.createElement("a");
    a.href = objectUrl;
    a.download = `${doc.document_type}-v${doc.current_version}`;
    a.click();
    window.URL.revokeObjectURL(objectUrl);
  }

  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-wrap items-end gap-3 rounded-md border border-border p-3">
        <div>
          <Label htmlFor="document_type">Document type</Label>
          <Input id="document_type" className="w-48" value={documentType} onChange={(e) => setDocumentType(e.target.value)} />
        </div>
        <div>
          <Label htmlFor="file">File</Label>
          <input
            id="file"
            ref={fileInputRef}
            type="file"
            className="block text-sm"
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file) upload.mutate(file);
            }}
          />
        </div>
        {upload.isPending && <p className="text-sm text-muted-foreground">Uploading…</p>}
        {serverError && <p className="w-full text-sm text-destructive">{serverError}</p>}
      </div>

      {query.isLoading && <p className="text-sm text-muted-foreground">Loading…</p>}
      {query.isError && (
        <p className="text-sm text-destructive">
          {query.error instanceof ApiError ? query.error.message : "Failed to load documents."}
        </p>
      )}
      <ul className="flex flex-col gap-2">
        {query.data?.map((doc) => (
          <li key={doc.id} className="flex items-center justify-between rounded-md border border-border p-3">
            <div>
              <p className="font-medium">{doc.document_type}</p>
              <p className="text-xs text-muted-foreground">
                v{doc.current_version} — uploaded {new Date(doc.created_at).toLocaleString()}
              </p>
            </div>
            <Button variant="outline" onClick={() => handleDownload(doc)}>
              Download
            </Button>
          </li>
        ))}
      </ul>
    </div>
  );
}
