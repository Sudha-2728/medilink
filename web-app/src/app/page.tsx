"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";

import { useAuth } from "@/lib/auth";

const PORTAL_BY_ROLE: Record<string, string> = {
  member: "/patient",
  hospital_staff: "/hospital",
  hospital_admin: "/hospital",
  platform_admin: "/admin",
};

export default function Home() {
  const { claims, isLoading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (isLoading) return;
    if (!claims) {
      router.replace("/login");
      return;
    }
    router.replace(PORTAL_BY_ROLE[claims.role] ?? "/login");
  }, [isLoading, claims, router]);

  return (
    <div className="flex min-h-screen items-center justify-center text-muted-foreground">
      <p>Loading…</p>
    </div>
  );
}
