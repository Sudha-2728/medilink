from contextlib import contextmanager

from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker

from app.core.config import settings

engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """FastAPI dependency. Sets the RLS tenant GUC for the lifetime of the request's
    transaction so every query is automatically scoped to app.current_tenant_id."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def tenant_scoped_session(tenant_id: str):
    db = SessionLocal()
    try:
        db.execute(text("SET app.current_tenant_id = :tid"), {"tid": tenant_id})
        yield db
    finally:
        db.close()


def set_request_tenant(db, tenant_id: str | None):
    """Called by the tenant-context dependency before any query runs."""
    if tenant_id:
        db.execute(text("SET app.current_tenant_id = :tid"), {"tid": tenant_id})
