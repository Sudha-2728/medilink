import pytest
from pydantic import ValidationError

from app.api.schemas import AuditEventCreate


def test_rejects_unknown_action():
    with pytest.raises(ValidationError):
        AuditEventCreate(
            tenant_id="11111111-1111-1111-1111-111111111111",
            actor_type="service",
            actor_id="document-service",
            event_type="clinical_record.read",
            action="obliterate",
        )


def test_accepts_valid_event():
    event = AuditEventCreate(
        tenant_id="11111111-1111-1111-1111-111111111111",
        actor_type="service",
        actor_id="document-service",
        event_type="clinical_record.read",
        action="read",
    )
    assert event.action == "read"
    assert event.metadata == {}
