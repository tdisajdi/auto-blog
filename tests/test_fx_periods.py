import pandas as pd
import explainer_engine as xe


def test_fx_periods_table_and_direction():
    idx = pd.date_range("2025-12-01", "2026-12-01", freq="B")
    fx = pd.Series([1466 - i * (1466 - 1327) / (len(idx) - 1) for i in range(len(idx))], index=idx)
    cache = {"SPY": {"returns": {"3개월": 2.0, "6개월": 4.0, "1년": 8.9}}, "360750.KS": {"returns": {"1년": 1.0}},
             "QQQ": {"returns": {"3개월": 1.0}}}
    table, facts = xe._fx_periods(fx, cache)
    assert "기간별로 보면" in table and "SPY" in table and "360750" not in table and "QQQ" not in table
    assert "모든 기간 같은 방향" in facts and "1년 달러 +8.9% → 원화 -1.4%" in facts
