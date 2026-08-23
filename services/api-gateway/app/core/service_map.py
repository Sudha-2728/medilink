"""The gateway's routing table: a URL path prefix maps to exactly one backend
service's base URL. web-app (and any other frontend) calls only the gateway,
never a service directly (section 4) — this table is the single place that
mapping lives, entirely config-driven via Settings, never a hardcoded URL
scattered through proxy logic (section 7c)."""

from app.core.config import settings


def build_service_map() -> dict[str, str]:
    return {
        "identity": settings.identity_service_url,
        "tenant": settings.tenant_service_url,
        "consent": settings.consent_service_url,
        "audit": settings.audit_service_url,
        "clinical": settings.clinical_record_service_url,
        "document": settings.document_service_url,
        "ai": settings.ai_orchestration_service_url,
        "retrieval": settings.retrieval_service_url,
        "billing": settings.billing_service_url,
        "notification": settings.notification_service_url,
    }


SERVICE_MAP = build_service_map()
