"use client";

import { RouteGuard } from "@/components/route-guard";
import { PortalNav } from "@/components/portal-nav";

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  return (
    <RouteGuard allowedRoles={["platform_admin"]}>
      <PortalNav
        title="Admin Portal"
        links={[
          { href: "/admin", label: "Tenants" },
          { href: "/admin/billing", label: "Billing" },
        ]}
      />
      <main className="mx-auto max-w-4xl p-4">{children}</main>
    </RouteGuard>
  );
}
