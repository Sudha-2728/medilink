from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

from app.core.config import settings
from app.core.service_map import SERVICE_MAP
from app.proxy import proxy_request


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.http_client = httpx.AsyncClient()
    yield
    await app.state.http_client.aclose()


app = FastAPI(title="api-gateway", version="0.1.0", lifespan=lifespan)

# web-app calls this gateway directly from the browser (section 4) — the
# browser enforces CORS on that cross-origin call regardless of what the
# backend services do, so the gateway (the one edge frontend code ever talks
# to) is where CORS has to be handled. CORSMiddleware also answers the OPTIONS
# preflight itself, before it would otherwise fall through to the catch-all
# proxy route (which doesn't accept OPTIONS and would 405 it).
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

FastAPIInstrumentor.instrument_app(app)


@app.get("/health")
def health():
    return {"status": "ok", "service": settings.service_name, "routed_services": list(SERVICE_MAP.keys())}


@app.api_route(
    "/{service_name}/{path:path}",
    methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
)
async def proxy(service_name: str, path: str, request: Request):
    """web-app (and any other frontend) calls only this gateway, never a
    service directly — e.g. GET /identity/users/me forwards to
    identity-service's GET /api/v1/users/me."""
    return await proxy_request(service_name, path, request, request.app.state.http_client)
