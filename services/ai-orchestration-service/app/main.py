from contextlib import asynccontextmanager

from fastapi import FastAPI
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

from app.api.routes import router
from app.core.config import settings
from app.core.consumer import start_background_consumer, stop_background_consumer


@asynccontextmanager
async def lifespan(app: FastAPI):
    start_background_consumer()
    yield
    stop_background_consumer()


app = FastAPI(title="ai-orchestration-service", version="0.1.0", lifespan=lifespan)
app.include_router(router, prefix="/api/v1")

FastAPIInstrumentor.instrument_app(app)


@app.get("/health")
def health():
    return {"status": "ok", "service": settings.service_name}
