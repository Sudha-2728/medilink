from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    service_name: str = "identity-service"
    database_url: str = "postgresql://postgres:postgres@localhost:5433/identity_service"

    keycloak_server_url: str = "http://localhost:8080"
    keycloak_realm: str = "medilink"
    keycloak_client_id: str = "identity-service"
    keycloak_client_secret: str = "changeme"
    keycloak_admin_username: str = "admin"
    keycloak_admin_password: str = "admin"

    jwt_signing_key: str = "dev-only-change-me"
    jwt_algorithm: str = "HS256"
    jwt_access_token_ttl_seconds: int = 900
    jwt_service_token_ttl_seconds: int = 300

    tenant_service_url: str = "http://tenant-service:8000"

    otel_exporter_otlp_endpoint: str = "http://localhost:4317"


settings = Settings()
