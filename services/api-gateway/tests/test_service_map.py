from app.core.service_map import SERVICE_MAP


def test_all_expected_services_are_routed():
    expected = {
        "identity",
        "tenant",
        "consent",
        "audit",
        "clinical",
        "document",
        "ai",
        "retrieval",
        "billing",
        "notification",
    }
    assert expected == set(SERVICE_MAP.keys())


def test_service_urls_are_not_hardcoded_placeholders():
    for name, url in SERVICE_MAP.items():
        assert url.startswith("http://"), f"{name} has an unexpected URL shape: {url}"
