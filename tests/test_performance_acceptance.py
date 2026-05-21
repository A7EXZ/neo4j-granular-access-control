from scripts.evaluate_performance_acceptance import evaluate


def test_evaluate_performance_acceptance_finds_capacity():
    rows = [
        {"concurrency": "1", "throughput_rps": "100", "p95_ms": "50", "p99_ms": "70", "error_rate_pct": "0"},
        {"concurrency": "10", "throughput_rps": "200", "p95_ms": "900", "p99_ms": "1100", "error_rate_pct": "0"},
        {"concurrency": "20", "throughput_rps": "210", "p95_ms": "1200", "p99_ms": "1400", "error_rate_pct": "0"},
    ]

    result = evaluate(rows, latency_slo_ms=1000, max_error_rate_pct=1)

    assert result["capacity_concurrency"] == 10
    assert result["profiles"][0]["passed"] is True
    assert result["profiles"][2]["passed"] is False
