from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    service_name: str = "billing-service"
    database_url: str = "postgresql://postgres:postgres@localhost:5441/billing_service"

    jwt_signing_key: str = "dev-only-change-me"
    jwt_algorithm: str = "HS256"

    tenant_service_url: str = "http://tenant-service:8000"

    stripe_api_key: str | None = None
    stripe_webhook_secret: str | None = None

    otel_exporter_otlp_endpoint: str = "http://localhost:4317"


settings = Settings()
