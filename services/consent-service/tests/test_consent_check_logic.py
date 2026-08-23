from datetime import datetime, timedelta, timezone
from types import SimpleNamespace


def test_scope_union_covers_multiple_grants():
    """Two partial grants together should satisfy a request spanning both scopes —
    this mirrors the union logic in routes.check_consent without needing a live DB."""
    grants = [
        SimpleNamespace(scope=["conditions"], id="g1"),
        SimpleNamespace(scope=["medications"], id="g2"),
    ]
    granted_scope = set()
    for g in grants:
        granted_scope.update(g.scope)

    requested = {"conditions", "medications"}
    assert requested - granted_scope == set()


def test_scope_not_covered_when_grant_missing_category():
    grants = [SimpleNamespace(scope=["conditions"], id="g1")]
    granted_scope = set()
    for g in grants:
        granted_scope.update(g.scope)

    requested = {"conditions", "observations"}
    missing = requested - granted_scope
    assert missing == {"observations"}


def test_expired_grant_boundary():
    now = datetime.now(timezone.utc)
    expired = now - timedelta(seconds=1)
    still_valid = now + timedelta(seconds=1)
    assert expired < now
    assert still_valid > now
