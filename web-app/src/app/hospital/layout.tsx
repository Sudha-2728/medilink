"use client";

import { RouteGuard } from "@/components/route-guard";
import { PortalNav } from "@/components/portal-nav";

export default function HospitalLayout({ children }: { children: React.ReactNode }) {
  return (
    <RouteGuard allowedRoles={["hospital_staff", "hospital_admin"]}>
      <PortalNav title="Hospital Portal" links={[{ href: "/hospital", label: "Patients" }]} />
      <main className="mx-auto max-w-6xl p-4">{children}</main>
    </RouteGuard>
  );
}
