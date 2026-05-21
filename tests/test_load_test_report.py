from scripts.generate_load_test_report import to_float, to_int


def test_report_numeric_helpers_handle_empty_values():
    row = {"a": "", "b": "5.7"}

    assert to_float(row, "a") == 0
    assert to_int(row, "b") == 5
