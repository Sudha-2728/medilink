# MediLink AI — Architecture

Multi-tenant healthcare SaaS. Microservices, one Postgres DB per service, Kafka event bus,
Keycloak for auth, service-to-service JWTs for internal calls.

See the master build prompt for full details. This doc is updated as services are built.

## Services status

| Service | Phase | Status |
|---|---|---|
| identity-service | A | scaffolded |
| tenant-service | A | scaffolded |
| consent-service | A | not started |
| audit-service | A | not started |
| clinical-record-service | B | not started |
| document-service | B | not started |
| ai-orchestration-service | C | not started |
| retrieval-service | C | not started |
| billing-service | D | not started |
| notification-service | D | not started |
| api-gateway | D | not started |
| web-app | E | not started |

## Non-negotiable rules (see master prompt for full text)

- No cross-service DB access.
- Every tenant-scoped table has `tenant_id` + RLS.
- Every clinical data read goes through consent-service.
- AI-extracted facts carry full provenance.
- Async via Kafka for OCR/LLM work.
- Service-to-service JWTs from identity-service.
