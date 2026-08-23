"use client";

import { RouteGuard } from "@/components/route-guard";
import { PortalNav } from "@/components/portal-nav";

export default function PatientLayout({ children }: { children: React.ReactNode }) {
  return (
    <RouteGuard allowedRoles={["member"]}>
      <PortalNav title="Patient Portal" links={[{ href: "/patient", label: "My records" }]} />
      <main className="mx-auto max-w-3xl p-4">{children}</main>
    </RouteGuard>
  );
}
