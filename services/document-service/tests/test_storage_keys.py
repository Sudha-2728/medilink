from app.core.storage import build_storage_key


def test_storage_key_is_tenant_prefixed():
    """The master prompt explicitly forbids storing documents under a shared path
    across tenants — the tenant_id must lead every key."""
    key = build_storage_key("tenant-a", "patient-1", "doc-1", 1, "report.pdf")
    assert key.startswith("tenant-a/")
    assert key == "tenant-a/patient-1/doc-1/v1/report.pdf"


def test_different_tenants_never_collide():
    key_a = build_storage_key("tenant-a", "patient-1", "doc-1", 1, "report.pdf")
    key_b = build_storage_key("tenant-b", "patient-1", "doc-1", 1, "report.pdf")
    assert key_a != key_b


def test_versions_get_distinct_keys():
    v1 = build_storage_key("tenant-a", "patient-1", "doc-1", 1, "report.pdf")
    v2 = build_storage_key("tenant-a", "patient-1", "doc-1", 2, "report.pdf")
    assert v1 != v2
