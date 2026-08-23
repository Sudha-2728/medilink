# MediLink AI

Multi-tenant healthcare SaaS platform. Microservices monorepo — see [docs/architecture.md](docs/architecture.md).

## Local dev

```bash
docker compose up -d identity-db tenant-db keycloak redpanda redis minio
```

Then per service, run Alembic migrations and start with uvicorn — see each
`services/<name>/README` section in `docs/architecture.md` (to be expanded per service).

Phase A (current): `identity-service`, `tenant-service`.
