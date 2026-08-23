from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    service_name: str = "document-service"
    database_url: str = "postgresql://postgres:postgres@localhost:5438/document_service"

    jwt_signing_key: str = "dev-only-change-me"
    jwt_algorithm: str = "HS256"

    identity_service_url: str = "http://identity-service:8000"
    consent_service_url: str = "http://consent-service:8000"

    s3_endpoint_url: str = "http://localhost:9000"
    s3_access_key: str = "minioadmin"
    s3_secret_key: str = "minioadmin"
    s3_bucket: str = "medilink-documents"
    s3_region: str = "us-east-1"

    kafka_bootstrap_servers: str = "localhost:9092"
    kafka_document_uploaded_topic: str = "document.uploaded"

    max_upload_size_bytes: int = 25 * 1024 * 1024

    otel_exporter_otlp_endpoint: str = "http://localhost:4317"


settings = Settings()
