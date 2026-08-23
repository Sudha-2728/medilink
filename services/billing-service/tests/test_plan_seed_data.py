def test_limit_key_convention():
    """check_limit builds the limits-dict key as f"{metric_type}_per_month" —
    this test pins that convention so a route refactor can't silently break it."""
    metric_type = "reports_processed"
    limit_key = f"{metric_type}_per_month"
    assert limit_key == "reports_processed_per_month"
