from fastapi import FastAPI
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

from app.api.routes import router
from app.core.config import settings

app = FastAPI(title="clinical-record-service", version="0.1.0")
app.include_router(router, prefix="/api/v1")

FastAPIInstrumentor.instrument_app(app)


@app.get("/health")
def health():
    return {"status": "ok", "service": settings.service_name}
