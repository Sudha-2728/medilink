"""Shared fixtures for the pytest suite.

Uses a fresh in-memory SQLite database per test (not the real medilink.db),
via SQLAlchemy's StaticPool so the single in-memory connection survives across
the session's lifetime for that one test.
"""

from datetime import date, datetime, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base
from app.models import Consent, Encounter, Hospital, User


@pytest.fixture()
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def hospital_a(db):
    h = Hospital(name="Hospital A", location="City A", hospital_code="HOSP-A-001")
    db.add(h)
    db.commit()
    db.refresh(h)
    return h


@pytest.fixture()
def hospital_b(db):
    h = Hospital(name="Hospital B", location="City B", hospital_code="HOSP-B-001")
    db.add(h)
    db.commit()
    db.refresh(h)
    return h


@pytest.fixture()
def patient(db):
    p = User(
        email="patient@example.com",
        password_hash="x",
        full_name="Test Patient",
        role="patient",
        ehr_id="EHR-2026-000001",
    )
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


def make_encounter(db, patient, hospital, diagnosis="", medications=None, visit_date=None, notes=None):
    e = Encounter(
        patient_id=patient.id,
        hospital_id=hospital.id,
        hospital_name=hospital.name,
        created_by_id=patient.id,
        doctor_name="Dr. Test",
        department="General",
        diagnosis=diagnosis,
        clinical_notes=notes,
        medications=medications,
        visit_date=visit_date or date(2026, 1, 1),
        created_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
    )
    db.add(e)
    db.commit()
    db.refresh(e)
    return e


def make_consent(db, patient, hospital, **overrides):
    c = Consent(patient_id=patient.id, hospital_id=hospital.id, **overrides)
    db.add(c)
    db.commit()
    db.refresh(c)
    return c
