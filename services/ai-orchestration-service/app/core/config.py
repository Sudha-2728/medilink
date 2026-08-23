from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    service_name: str = "ai-orchestration-service"
    database_url: str = "postgresql://postgres:postgres@localhost:5439/ai_orchestration_service"

    jwt_signing_key: str = "dev-only-change-me"
    jwt_algorithm: str = "HS256"

    identity_service_url: str = "http://identity-service:8000"
    tenant_service_url: str = "http://tenant-service:8000"
    consent_service_url: str = "http://consent-service:8000"
    document_service_url: str = "http://document-service:8000"
    clinical_record_service_url: str = "http://clinical-record-service:8000"
    retrieval_service_url: str = "http://retrieval-service:8000"

    kafka_bootstrap_servers: str = "localhost:9092"
    kafka_document_uploaded_topic: str = "document.uploaded"
    kafka_consumer_group: str = "ai-orchestration-service"

    google_api_key: str | None = None
    gemini_model: str = "gemini-2.5-flash"

    # Fallback only — the authoritative value lives in the system_config table
    # (hot-reloadable, section 7b) and is fetched fresh on every pipeline run.
    default_confidence_threshold: float = 0.75

    otel_exporter_otlp_endpoint: str = "http://localhost:4317"


settings = Settings()
