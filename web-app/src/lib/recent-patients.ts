/**
 * clinical-record-service has no "list patients for this tenant" endpoint (only
 * create + get-by-id), so there is no real patient directory to page through
 * yet. This is a purely local, client-side convenience list of patient IDs
 * this browser has created or visited — not a backend feature, and not
 * synced across staff members or devices. A real directory would be a
 * natural addition to clinical-record-service (GET /patients?tenant scoped,
 * paginated) once needed.
 */

const KEY = "medilink_recent_patients";

export interface RecentPatient {
  id: string;
  name: string;
}

export function getRecentPatients(): RecentPatient[] {
  if (typeof window === "undefined") return [];
  try {
    return JSON.parse(window.localStorage.getItem(KEY) ?? "[]");
  } catch {
    return [];
  }
}

export function addRecentPatient(patient: RecentPatient) {
  if (typeof window === "undefined") return;
  const existing = getRecentPatients().filter((p) => p.id !== patient.id);
  const updated = [patient, ...existing].slice(0, 20);
  window.localStorage.setItem(KEY, JSON.stringify(updated));
}
