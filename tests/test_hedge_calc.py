import pandas as pd
from site_pages import kr_adjust as k


def test_hedge_table_uses_previous_us_close_and_gap():
    i = pd.bdate_range("2023-12-28", "2026-01-05")
    us = pd.Series([100 * 1.0004 ** n for n in range(len(i))], index=i)
    fx = pd.Series([1000 + n for n in range(len(i))], index=i)
    df = k.hedge_table(us.shift(1).bfill() * 5, us, fx)      # 비용 0인 환헤지 = 미국 전날 종가 그대로
    assert df["달러"].iloc[5] == us[us.index < df.index[5]].iloc[-1]
    out = "\n".join(k.hedge_lines(df, "x"))
    assert "헤지 차이 +0.00%" in out and "2025 " in out
    assert "환헤지가 나은 비율 0.0%" in out                   # 환율이 계속 오름 → 환노출이 늘 나음
