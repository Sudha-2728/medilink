from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    service_name: str = "api-gateway"

    jwt_signing_key: str = "dev-only-change-me"
    jwt_algorithm: str = "HS256"

    redis_url: str = "redis://localhost:6379/0"

    # web-app's origin(s) — comma-separated. The browser enforces CORS on
    # requests to this gateway, so it must be explicit, not "*", since
    # allow_credentials=True (needed for the Authorization header) forbids a
    # wildcard origin under the CORS spec.
    cors_allowed_origins_raw: str = "http://localhost:3000"

    @property
    def cors_allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_allowed_origins_raw.split(",") if origin.strip()]

    # Every downstream service URL is config, never hardcoded in proxy code
    # (section 7c) — this is the one place the gateway's routing table lives.
    identity_service_url: str = "http://identity-service:8000"
    tenant_service_url: str = "http://tenant-service:8000"
    consent_service_url: str = "http://consent-service:8000"
    audit_service_url: str = "http://audit-service:8000"
    clinical_record_service_url: str = "http://clinical-record-service:8000"
    document_service_url: str = "http://document-service:8000"
    ai_orchestration_service_url: str = "http://ai-orchestration-service:8000"
    retrieval_service_url: str = "http://retrieval-service:8000"
    billing_service_url: str = "http://billing-service:8000"
    notification_service_url: str = "http://notification-service:8000"

    # Fallback only, used for unauthenticated requests (no tenant_id to key on)
    # and if tenant-service is unreachable when resolving a tenant's real limit.
    default_rate_limit_per_minute: int = 60
    rate_limit_config_cache_ttl_seconds: int = 60

    proxy_timeout_seconds: float = 30.0

    otel_exporter_otlp_endpoint: str = "http://localhost:4317"


settings = Settings()
