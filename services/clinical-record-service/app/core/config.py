from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    service_name: str = "clinical-record-service"
    database_url: str = "postgresql://postgres:postgres@localhost:5437/clinical_record_service"

    jwt_signing_key: str = "dev-only-change-me"
    jwt_algorithm: str = "HS256"

    identity_service_url: str = "http://identity-service:8000"
    consent_service_url: str = "http://consent-service:8000"

    otel_exporter_otlp_endpoint: str = "http://localhost:4317"


settings = Settings()
