from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    service_name: str = "notification-service"
    database_url: str = "postgresql://postgres:postgres@localhost:5442/notification_service"

    jwt_signing_key: str = "dev-only-change-me"
    jwt_algorithm: str = "HS256"

    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_from_address: str | None = None

    webhook_timeout_seconds: float = 5.0

    otel_exporter_otlp_endpoint: str = "http://localhost:4317"


settings = Settings()
