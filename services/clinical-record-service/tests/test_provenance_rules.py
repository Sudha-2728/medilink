import uuid

import pytest
from pydantic import ValidationError

from app.api.schemas import ConditionCreate


def _base(**overrides):
    data = dict(
        patient_id=uuid.uuid4(),
        code="E11.9",
        display="Type 2 diabetes mellitus",
    )
    data.update(overrides)
    return data


def test_ai_extracted_requires_model_name():
    with pytest.raises(ValidationError):
        ConditionCreate(source="ai-extracted", confidence_score=0.9, **_base())


def test_ai_extracted_with_model_name_is_valid():
    condition = ConditionCreate(source="ai-extracted", confidence_score=0.9, extracted_by_model="gemini-2.5", **_base())
    assert condition.source == "ai-extracted"
    assert condition.confidence_score == 0.9


def test_clinician_verified_cannot_carry_confidence_score():
    """Never let a client hand-craft a fact that looks clinician-verified with an
    AI confidence score attached — that status only comes from POST .../verify."""
    with pytest.raises(ValidationError):
        ConditionCreate(source="clinician-verified", confidence_score=0.9, **_base())


def test_clinician_verified_without_confidence_score_is_valid():
    condition = ConditionCreate(source="clinician-verified", **_base())
    assert condition.source == "clinician-verified"


def test_rejects_unknown_source():
    with pytest.raises(ValidationError):
        ConditionCreate(source="guessed", **_base())
