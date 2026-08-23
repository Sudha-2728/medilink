from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

from app.api.routes import router
from app.core.config import settings
from app.core.stripe_client import StripeConfigError

app = FastAPI(title="billing-service", version="0.1.0")
app.include_router(router, prefix="/api/v1")

FastAPIInstrumentor.instrument_app(app)


@app.exception_handler(StripeConfigError)
async def stripe_config_error_handler(request: Request, exc: StripeConfigError):
    """A missing Stripe key must surface as a clear, actionable 503 — never as an
    unhandled 500 that looks like a bug rather than a deployment/config gap."""
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@app.get("/health")
def health():
    return {"status": "ok", "service": settings.service_name}
