import pandas as pd

from services.data_validator import validate_dataframe


def test_validator_detects_null_duplicate_out_of_range():
    df = pd.DataFrame([
        {"draw_date": "2026-01-01", "period": 1, "n1": 1, "n2": 2, "n3": 3, "n4": 4, "n5": 5, "n6": 99, "special": 1},
        {"draw_date": "2026-01-02", "period": 1, "n1": 1, "n2": None, "n3": 3, "n4": 4, "n5": 5, "n6": 6, "special": 9},
    ])
    r = validate_dataframe("威力彩", df)
    assert r["duplicate_period_count"] == 1
    assert r["null_count"] >= 1
    assert r["number_out_of_range_count"] >= 2
    assert r["status"] == "failed"

