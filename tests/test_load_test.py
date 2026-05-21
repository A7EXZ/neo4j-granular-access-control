from scripts.load_test import sample_stats, summarize_samples


def test_load_test_summary_contains_throughput_and_error_rate():
    samples = [
        {"ok": True, "latency_ms": 10.0},
        {"ok": True, "latency_ms": 20.0},
        {"ok": False, "latency_ms": 30.0},
    ]

    summary = summarize_samples(samples, elapsed_seconds=1.5, concurrency=3, duration_seconds=10, warmup_seconds=2)

    assert summary["total_requests"] == 3
    assert summary["successful_requests"] == 2
    assert summary["failed_requests"] == 1
    assert summary["throughput_rps"] == 2
    assert round(summary["error_rate_pct"], 2) == 33.33
    assert summary["p95_ms"] > summary["median_ms"]


def test_sample_stats_handles_empty_values():
    stats = sample_stats([])

    assert stats["mean_ms"] == 0.0
    assert stats["p95_ms"] == 0.0
