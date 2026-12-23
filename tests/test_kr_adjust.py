"""12-22: 분배금 기록이 한쪽만 있는 두 ETF는 가격만으로 다시 비교(1658)."""
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site_pages"))
import kr_adjust  # noqa: E402
from ondo import kr_prices  # noqa: E402


def test_price_only_common_window():
    a = pd.Series([50, 100, 60, 120], index=pd.to_datetime(["2023-01-02", "2024-01-02", "2024-12-30", "2025-01-02"]))
    b = pd.Series([200, 100, 300], index=pd.to_datetime(["2024-01-02", "2024-12-30", "2025-01-02"]))
    out = kr_adjust.price_only({"A": a, "B": b})
    assert "2024-01-02~2025-01-02" in out[0]
    assert "+20.0%, 최대 낙폭 -40.0%" in out[1] and "2024 -40.0%, 2025 +100.0%" in out[1]
    assert "+50.0%, 최대 낙폭 -50.0%" in out[2]


def test_missing_dividends_found():
    """12-23 466930: 2025-05 뒤 분배금이 우리 종가에 반영되지 않음 → 분배락일 앞뒤 비율이 그대로면 빠진 것."""
    ix = pd.to_datetime(["2024-01-02", "2024-06-03", "2025-06-02", "2026-06-01"])
    raw = pd.Series([100.0, 98.0, 110.0, 120.0], index=ix)
    f = pd.Series([98.0, 98.0, 110.0, 120.0], index=ix)      # 첫 분배금(2원)만 반영
    dv = pd.Series([2.0, 3.0], index=ix[[1, 3]])
    m = kr_prices.missing_dividends(f, raw, dv)
    assert [(str(d), v) for d, v, _ in m] == [("2026-06-01", 3.0)], m
    g = kr_prices.fill_dividends(f, raw, dv)
    assert abs(g.iloc[2] - 110 * (1 - 3 / 110)) < 1e-9 and g.iloc[3] == 120 and f.iloc[2] == 110


def test_change_uses_calendar():
    ix = pd.bdate_range("2024-01-01", "2026-12-22")
    c = pd.Series(range(1, len(ix) + 1), index=ix, dtype=float)
    assert abs(kr_prices.change(c, 12) - (c.iloc[-1] / c["2025-12-22"] - 1) * 100) < 1e-9
    assert kr_prices.change(c.iloc[-30:], 12) is None


def test_returns_at_old_vs_calendar():
    ix = pd.bdate_range("2021-01-01", "2026-12-22")
    c = pd.Series(range(100, 100 + len(ix)), index=ix, dtype=float)
    d, old, new = kr_adjust.returns_at(c, "2026-12-05")          # 토요일 → 금요일
    assert d == "2026-12-04"
    e = c[:"2026-12-04"]
    assert abs(old["1년"] - (e.iloc[-1] / e.iloc[-251] - 1) * 100) < 1e-9
    assert abs(new["1년"] - (e.iloc[-1] / c["2025-12-04"] - 1) * 100) < 1e-9 and new["연평균"] > 0


def test_returns_route_args(monkeypatch, capsys):
    """12-23: '@'가 look.py 글자 거르기에서 빠져 실행이 실패 → 실제 입력 길로 시험."""
    import look
    ix = pd.bdate_range("2021-01-01", "2026-12-22")
    monkeypatch.setattr(kr_prices, "load", lambda c, start=None: pd.DataFrame({"Close": range(100, 100 + len(ix))}, index=ix))
    assert look.main("kr-adjust:returns,395160=2026-12-01") == 0
    assert "[395160] 2026-12-01 1개월" in capsys.readouterr().out


def test_open_market_row_dropped_and_dated():
    """12-23 1247: 장중 가격이 그날 기준으로 나감 → 장이 끝난 날까지만, 자료에는 그 종가 날짜."""
    ix = pd.to_datetime(["2026-12-07", "2026-12-08"])
    df = pd.DataFrame({"Close": [100.0, 97.0]}, index=ix)
    assert len(kr_prices.closed_only(df, pd.Timestamp("2026-12-08 11:00"))) == 1
    assert len(kr_prices.closed_only(df, pd.Timestamp("2026-12-08 15:40"))) == 2
    assert len(kr_prices.closed_only(df, pd.Timestamp("2026-12-09 08:00"))) == 2


def test_living_reads_both_return_labels():
    from ondo import living
    for label in ("기간별 가격 수익률", "기간별 수익률"):
        f = f"자료\n[498400 - KODEX]\n- {label}(2026년 12월 07일 기준, 배당(분배금) 재투자 기준): 1개월 +4.21%, 1년 +31.05%\n"
        out = living.parse_facts(f)
        assert "+31.05%" in str(out)
