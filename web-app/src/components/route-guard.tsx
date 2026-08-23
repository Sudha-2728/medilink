"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";

import { useAuth } from "@/lib/auth";

export function RouteGuard({ allowedRoles, children }: { allowedRoles: string[]; children: React.ReactNode }) {
  const { claims, isLoading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (isLoading) return;
    if (!claims) {
      router.replace("/login");
      return;
    }
    if (!allowedRoles.includes(claims.role)) {
      router.replace("/login");
    }
  }, [isLoading, claims, allowedRoles, router]);

  if (isLoading || !claims || !allowedRoles.includes(claims.role)) {
    return (
      <div className="flex min-h-screen items-center justify-center text-muted-foreground">
        <p>Loading…</p>
      </div>
    );
  }

  return <>{children}</>;
}
