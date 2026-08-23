/**
 * Same rationale as recent-patients.ts: tenant-service has no "list all
 * tenants" endpoint (only create + get-by-id + config), so there is no
 * backend-driven tenant directory yet. This is a local-browser convenience
 * list only.
 */

const KEY = "medilink_recent_tenants";

export interface RecentTenant {
  id: string;
  name: string;
}

export function getRecentTenants(): RecentTenant[] {
  if (typeof window === "undefined") return [];
  try {
    return JSON.parse(window.localStorage.getItem(KEY) ?? "[]");
  } catch {
    return [];
  }
}

export function addRecentTenant(tenant: RecentTenant) {
  if (typeof window === "undefined") return;
  const existing = getRecentTenants().filter((t) => t.id !== tenant.id);
  const updated = [tenant, ...existing].slice(0, 20);
  window.localStorage.setItem(KEY, JSON.stringify(updated));
}
