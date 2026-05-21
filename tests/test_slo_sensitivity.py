from scripts.evaluate_slo_sensitivity import capacity_for


def test_capacity_for_uses_latency_and_error_rate():
    rows = [
        {"concurrency": "1", "throughput_rps": "100", "p95_ms": "100", "error_rate_pct": "0"},
        {"concurrency": "2", "throughput_rps": "150", "p95_ms": "900", "error_rate_pct": "2"},
        {"concurrency": "3", "throughput_rps": "160", "p95_ms": "1200", "error_rate_pct": "0"},
    ]

    result = capacity_for(rows, latency_slo_ms=1000, max_error_rate_pct=1)

    assert result["concurrency"] == "1"
