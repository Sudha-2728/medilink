from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    service_name: str = "audit-service"
    database_url: str = "postgresql://postgres:postgres@localhost:5436/audit_service"

    jwt_signing_key: str = "dev-only-change-me"
    jwt_algorithm: str = "HS256"

    otel_exporter_otlp_endpoint: str = "http://localhost:4317"


settings = Settings()
