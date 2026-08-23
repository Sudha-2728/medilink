from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    service_name: str = "retrieval-service"
    database_url: str = "postgresql://postgres:postgres@localhost:5440/retrieval_service"

    jwt_signing_key: str = "dev-only-change-me"
    jwt_algorithm: str = "HS256"

    identity_service_url: str = "http://identity-service:8000"
    consent_service_url: str = "http://consent-service:8000"

    # Must match the pgvector column width in the 0001 migration if changed.
    embedding_dimensions: int = 384

    otel_exporter_otlp_endpoint: str = "http://localhost:4317"


settings = Settings()
