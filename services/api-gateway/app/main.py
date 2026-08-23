from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Request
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
