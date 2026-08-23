import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.schemas import (
    ConditionCreate,
    ConditionOut,
    EncounterCreate,
    EncounterOut,
    MedicationCreate,
    MedicationOut,
    ObservationCreate,
    ObservationOut,
    PatientCreate,
    PatientOut,
)
from app.core.consent_gate import require_consent
from app.core.db import get_db, set_request_tenant
from app.core.security import get_current_claims, get_staff_or_pipeline_claims, require_role
from app.models.condition import Condition
from app.models.encounter import Encounter
from app.models.medication import MedicationStatement
from app.models.observation import Observation
from app.models.patient import Patient

router = APIRouter()

_STAFF_ROLES = ("hospital_staff", "hospital_admin", "platform_admin")


def _resolve_writer_tenant(claims: dict, payload_tenant_id: uuid.UUID | None) -> uuid.UUID:
    if claims.get("token_kind") == "service":
        if payload_tenant_id is None:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "tenant_id is required for service-token writes")
        return payload_tenant_id
    return uuid.UUID(claims["tenant_id"])


# ---------------------------------------------------------------------------
# Patients
# ---------------------------------------------------------------------------


@router.post("/patients", response_model=PatientOut, status_code=status.HTTP_201_CREATED)
def create_patient(
    payload: PatientCreate,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(*_STAFF_ROLES)),
):
    tenant_id = uuid.UUID(claims["tenant_id"])
    set_request_tenant(db, str(tenant_id))
    patient = Patient(id=uuid.uuid4(), tenant_id=tenant_id, **payload.model_dump())
    db.add(patient)
    db.commit()
    db.refresh(patient)
    return patient


@router.get("/patients/{patient_id}", response_model=PatientOut)
def get_patient(
    patient_id: uuid.UUID,
    purpose: str = Query(...),
    db: Session = Depends(get_db),
    claims: dict = Depends(get_current_claims),
):
    tenant_id = claims["tenant_id"]
    require_consent(tenant_id, str(patient_id), scope=["demographics"], purpose=purpose)
    set_request_tenant(db, tenant_id)
    patient = db.get(Patient, patient_id)
    if patient is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Patient not found")
    return patient


# ---------------------------------------------------------------------------
# Encounters
# ---------------------------------------------------------------------------


@router.post("/encounters", response_model=EncounterOut, status_code=status.HTTP_201_CREATED)
def create_encounter(
    payload: EncounterCreate,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(*_STAFF_ROLES)),
):
    tenant_id = uuid.UUID(claims["tenant_id"])
    set_request_tenant(db, str(tenant_id))
    encounter = Encounter(id=uuid.uuid4(), tenant_id=tenant_id, **payload.model_dump())
    db.add(encounter)
    db.commit()
    db.refresh(encounter)
    return encounter


@router.get("/encounters", response_model=list[EncounterOut])
def list_encounters(
    patient_id: uuid.UUID,
    purpose: str = Query(...),
    db: Session = Depends(get_db),
    claims: dict = Depends(get_current_claims),
):
    tenant_id = claims["tenant_id"]
    require_consent(tenant_id, str(patient_id), scope=["encounters"], purpose=purpose)
    set_request_tenant(db, tenant_id)
    rows = db.execute(select(Encounter).where(Encounter.patient_id == patient_id)).scalars().all()
    return rows


# ---------------------------------------------------------------------------
# Conditions — the flagship AI-extracted-fact resource
# ---------------------------------------------------------------------------


@router.post("/conditions", response_model=ConditionOut, status_code=status.HTTP_201_CREATED)
def create_condition(
    payload: ConditionCreate,
    db: Session = Depends(get_db),
    claims: dict = Depends(get_staff_or_pipeline_claims),
):
    tenant_id = _resolve_writer_tenant(claims, payload.tenant_id)
    set_request_tenant(db, str(tenant_id))

    data = payload.model_dump(exclude={"tenant_id"})
    # verified_by is never client-supplied: a clinician-verified fact is only ever
    # produced by POST /conditions/{id}/verify, which stamps the acting clinician's
    # own id — never trust the caller to assert someone else verified this.
    condition = Condition(id=uuid.uuid4(), tenant_id=tenant_id, hospital_id=tenant_id, verified_by=None, **data)
    db.add(condition)
    db.commit()
    db.refresh(condition)
    return condition


@router.get("/conditions", response_model=list[ConditionOut])
def list_conditions(
    patient_id: uuid.UUID,
    purpose: str = Query(...),
    db: Session = Depends(get_db),
    claims: dict = Depends(get_current_claims),
):
    tenant_id = claims["tenant_id"]
    require_consent(tenant_id, str(patient_id), scope=["conditions"], purpose=purpose)
    set_request_tenant(db, tenant_id)
    rows = db.execute(select(Condition).where(Condition.patient_id == patient_id)).scalars().all()
    return rows


@router.post("/conditions/{condition_id}/verify", response_model=ConditionOut)
def verify_condition(
    condition_id: uuid.UUID,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(*_STAFF_ROLES)),
):
    """The only path by which a fact's status becomes clinician-verified — never
    automatic, always an explicit clinician action, per the master prompt."""
    set_request_tenant(db, claims["tenant_id"])
    condition = db.get(Condition, condition_id)
    if condition is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Condition not found")
    if condition.source == "clinician-verified":
        raise HTTPException(status.HTTP_409_CONFLICT, "Already clinician-verified")

    condition.source = "clinician-verified"
    condition.verified_by = uuid.UUID(claims["sub"])
    condition.confidence_score = None
    db.commit()
    db.refresh(condition)
    return condition


# ---------------------------------------------------------------------------
# Medications
# ---------------------------------------------------------------------------


@router.post("/medications", response_model=MedicationOut, status_code=status.HTTP_201_CREATED)
def create_medication(
    payload: MedicationCreate,
    db: Session = Depends(get_db),
    claims: dict = Depends(get_staff_or_pipeline_claims),
):
    tenant_id = _resolve_writer_tenant(claims, payload.tenant_id)
    set_request_tenant(db, str(tenant_id))
    med = MedicationStatement(
        id=uuid.uuid4(), tenant_id=tenant_id, hospital_id=tenant_id, verified_by=None, **payload.model_dump(exclude={"tenant_id"})
    )
    db.add(med)
    db.commit()
    db.refresh(med)
    return med


@router.get("/medications", response_model=list[MedicationOut])
def list_medications(
    patient_id: uuid.UUID,
    purpose: str = Query(...),
    db: Session = Depends(get_db),
    claims: dict = Depends(get_current_claims),
):
    tenant_id = claims["tenant_id"]
    require_consent(tenant_id, str(patient_id), scope=["medications"], purpose=purpose)
    set_request_tenant(db, tenant_id)
    rows = db.execute(select(MedicationStatement).where(MedicationStatement.patient_id == patient_id)).scalars().all()
    return rows


@router.post("/medications/{medication_id}/verify", response_model=MedicationOut)
def verify_medication(
    medication_id: uuid.UUID,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(*_STAFF_ROLES)),
):
    set_request_tenant(db, claims["tenant_id"])
    med = db.get(MedicationStatement, medication_id)
    if med is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Medication not found")
    if med.source == "clinician-verified":
        raise HTTPException(status.HTTP_409_CONFLICT, "Already clinician-verified")

    med.source = "clinician-verified"
    med.verified_by = uuid.UUID(claims["sub"])
    med.confidence_score = None
    db.commit()
    db.refresh(med)
    return med


# ---------------------------------------------------------------------------
# Observations
# ---------------------------------------------------------------------------


@router.post("/observations", response_model=ObservationOut, status_code=status.HTTP_201_CREATED)
def create_observation(
    payload: ObservationCreate,
    db: Session = Depends(get_db),
    claims: dict = Depends(get_staff_or_pipeline_claims),
):
    tenant_id = _resolve_writer_tenant(claims, payload.tenant_id)
    set_request_tenant(db, str(tenant_id))
    obs = Observation(
        id=uuid.uuid4(), tenant_id=tenant_id, hospital_id=tenant_id, verified_by=None, **payload.model_dump(exclude={"tenant_id"})
    )
    db.add(obs)
    db.commit()
    db.refresh(obs)
    return obs


@router.get("/observations", response_model=list[ObservationOut])
def list_observations(
    patient_id: uuid.UUID,
    purpose: str = Query(...),
    db: Session = Depends(get_db),
    claims: dict = Depends(get_current_claims),
):
    tenant_id = claims["tenant_id"]
    require_consent(tenant_id, str(patient_id), scope=["observations"], purpose=purpose)
    set_request_tenant(db, tenant_id)
    rows = db.execute(select(Observation).where(Observation.patient_id == patient_id)).scalars().all()
    return rows


@router.post("/observations/{observation_id}/verify", response_model=ObservationOut)
def verify_observation(
    observation_id: uuid.UUID,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(*_STAFF_ROLES)),
):
    set_request_tenant(db, claims["tenant_id"])
    obs = db.get(Observation, observation_id)
    if obs is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Observation not found")
    if obs.source == "clinician-verified":
        raise HTTPException(status.HTTP_409_CONFLICT, "Already clinician-verified")

    obs.source = "clinician-verified"
    obs.verified_by = uuid.UUID(claims["sub"])
    obs.confidence_score = None
    db.commit()
    db.refresh(obs)
    return obs
