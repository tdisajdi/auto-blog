"""12-29 미국 주식·ETF 원화 비교(site_pages/kr_adjust.won_lines): 해마다·낙폭·보유 기간 비율을 손으로 아는 값과 대조."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site_pages"))
import pandas as pd
import kr_adjust as k


def test_won_lines_known_values():
    days = pd.bdate_range("2013-12-31", "2026-12-24")
    a = pd.Series(100.0, index=days)
    a[days >= "2020-01-01"] = 50.0      # 2020년 -50%
    a[days >= "2022-01-01"] = 200.0     # 2022년 4배
    b = pd.Series(100.0, index=days)
    fx = pd.Series(1000.0, index=days)
    fx[days >= "2024-01-01"] = 1100.0   # 2024년 원화 +10%
    t = "\n".join(k.won_lines({"A": a, "B": b}, fx))
    won = t.split("원화 분배금")[1]
    assert "A: +120.0% (100만 원 → 220만 원), 최대 낙폭 -50.0%" in won
    assert "2020 -50.0%" in won and "2022 +300.0%" in won and "2024 +10.0%" in won
    assert "회복 2022-01-03" in won
    assert "2024 +0.0%" in t.split("원화 분배금")[0]      # 달러로는 그대로
    assert "A > B" in won
