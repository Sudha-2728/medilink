export interface JwtClaims {
  sub: string;
  tenant_id: string;
  role: string;
  user_type: string;
  token_kind: "user";
  exp: number;
}

export interface Tenant {
  id: string;
  name: string;
  slug: string;
  data_residency_region: string;
  is_active: boolean;
  created_at: string;
}

export interface TenantConfig {
  config_key: string;
  config_value: Record<string, unknown>;
  updated_at: string;
}

export interface Patient {
  id: string;
  tenant_id: string;
  identity_user_id: string;
  given_name: string;
  family_name: string;
  birth_date: string | null;
  gender: string | null;
  created_at: string;
}

export interface ClinicalFact {
  id: string;
  tenant_id: string;
  patient_id: string;
  code: string;
  display: string;
  source: "ai-extracted" | "clinician-verified";
  confidence_score: number | null;
  extracted_by_model: string | null;
  verified_by: string | null;
  hospital_id: string;
  created_at: string;
}

export interface ConsentGrant {
  id: string;
  tenant_id: string;
  patient_id: string;
  scope: string[];
  purpose: string;
  status: string;
  granted_at: string;
  expires_at: string;
  revoked_at: string | null;
}

export interface DocumentRecord {
  id: string;
  tenant_id: string;
  patient_id: string;
  document_type: string;
  current_version: number;
  uploaded_by: string;
  created_at: string;
  updated_at: string;
}

export interface Notification {
  id: string;
  tenant_id: string;
  recipient_user_id: string | null;
  channel: string;
  target: string;
  notification_type: string;
  subject: string;
  body: string;
  status: string;
  error: string | null;
  created_at: string;
  sent_at: string | null;
}

export interface UsageSummaryItem {
  metric_type: string;
  total: number;
}

export interface LimitCheck {
  allowed: boolean;
  metric_type: string;
  current_usage: number;
  limit: number | null;
  plan_tier: string;
}
