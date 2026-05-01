from tests.scenario_catalog import SCENARIOS


def test_second_stage_contains_at_least_30_test_scenarios():
    assert len(SCENARIOS) >= 30


def test_second_stage_scenarios_cover_required_actions():
    queries = " ".join(scenario["query"].upper() for scenario in SCENARIOS)

    assert "MATCH" in queries
    assert "CREATE" in queries
    assert "SET" in queries
    assert "DELETE" in queries


def test_benchmark_contains_representative_query_set():
    from scripts.benchmark import BENCHMARK_QUERIES

    categories = {query["category"] for query in BENCHMARK_QUERIES}

    assert len(BENCHMARK_QUERIES) >= 10
    assert "positive_read" in categories
    assert "negative_read" in categories
    assert "aggregate_read" in categories
    assert "point_lookup_allowed" in categories
    assert "point_lookup_denied" in categories
