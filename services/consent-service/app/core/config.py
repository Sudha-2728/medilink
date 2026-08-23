from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    service_name: str = "consent-service"
    database_url: str = "postgresql://postgres:postgres@localhost:5435/consent_service"

    jwt_signing_key: str = "dev-only-change-me"
    jwt_algorithm: str = "HS256"

    tenant_service_url: str = "http://tenant-service:8000"

    # Fallback used only if a tenant has no consent_defaults config yet.
    default_expiry_days: int = 365

    otel_exporter_otlp_endpoint: str = "http://localhost:4317"


settings = Settings()
