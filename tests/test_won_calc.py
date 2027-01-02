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


def test_income_lines_known_values():
    """12-29 771: 100달러에 산 종목이 해마다 4달러 → 4%, 원/달러 1,000에서 1,000만 원이면 해마다 40만 원."""
    days = pd.bdate_range("2014-12-31", "2026-12-24")
    px = pd.Series(100.0, index=days)
    fx = pd.Series(1000.0, index=days)
    fx[days >= "2020-01-01"] = 1100.0
    hi = pd.Series(4.0, index=pd.to_datetime([f"{y}-06-15" for y in range(2015, 2027)]))
    up = pd.Series([1.0 * 1.1 ** i for i in range(12)], index=hi.index)
    t = k.income_lines({"HI": px, "UP": px * 2}, {"HI": hi, "UP": up}, fx)
    ten = "\n".join(t).split("[배당 5년]")[0]
    assert "2015-12-31 종가에 1,000만 원씩" in ten
    assert "HI: 산 값 $100.00, 산 해 배당률 4.00%, 받은 배당 합계 468.0만 원, 평가액 1,100만 원" in ten   # 4년×40 + 7년×44
    assert "2016 40.0" in ten and "2020 44.0" in ten and "2025 4.00" in ten
    assert "연평균 +10.0%" in ten and "산 해 배당률 0.50%" in ten


def test_dist_lines_finds_missing_payment():
    """12-30 KODEX 은행: 야후에 2022년 분배금이 없어도 수정주가 비율로 찾아 재투자 수익률에 넣는다."""
    days = pd.bdate_range("2014-12-31", "2026-12-24")
    raw = pd.Series(10000.0, index=days)
    adj = raw.copy()
    adj[days < "2022-04-28"] *= 0.95      # 500원 분배
    adj[days < "2020-04-28"] *= 0.97      # 300원 분배
    t = k.dist_lines("X", adj, raw, pd.Series({pd.Timestamp("2020-04-28"): 300.0}))
    s = "\n".join(t)
    assert "야후에 없음: 2022-04-28 약 500원(5.0%)" in s and "수정주가에 없음: 없음" in s
    assert "2020 +3.1%" in s and "2022 +5.3%" in s and "2021 +0.0%" in s


def test_dist_on_last_day_is_found():
    """12-30 1834: 마지막 날(12-29)이 분배락이면 놓쳐 069500 2026년이 +36.0% 대신 +34.4%로 나옴."""
    from site_pages import kr_adjust as k
    ix = pd.bdate_range("2026-01-02", "2026-12-29")
    raw = pd.Series(10000.0, index=ix)
    adj = raw * 0.99
    adj.iloc[-1] = 10000.0
    got = k.implied_dists(adj, raw)
    assert [d for d, _ in got] == [ix[-1]] and abs(got[0][1] - 100) < 1


def test_rotation():
    """12-30 IDEAS 28: 전년도 1등을 다음 해 드는 계산 - 손으로 셈한 값과 맞는지, 안 끝난 해는 빼는지."""
    import pandas as pd
    import guide_calcs as g
    d = pd.to_datetime(["2019-12-30", "2020-12-30", "2021-12-30", "2022-12-30", "2023-01-05"])
    mk = lambda *v: pd.Series([float(x) for x in v], d[-len(v):])
    s = {"B": mk(100, 110, 121, 121, 500), "X": mk(100, 150, 135, 148.5, 900), "Y": mk(100, 90, 180, 90, 1), "Z": mk(100, 50, 50)}
    r = g.calc_rotation(s, "B", 2020)
    assert (r["last"], r["n"], r["short"]) == (2022, 2, ["Z"])
    assert [(x["top"], round(x["win"], 1), x["rank"]) for x in r["rows"]] == [("X", -10.0, 2), ("Y", -50.0, 2)]
    assert {k: round(v, 1) for k, v in r["cum"][2022].items()} == {"win": -55.0, "lose": 120.0, "avg": 16.0, "bench": 10.0}
    assert r["beat"] == {"win": 0, "lose": 2, "avg": 1}
    assert [c for _, c in r["now"]] == ["X", "Y"] and [round(v, 1) for v in r["without"][2021]] == [-50.0, 0.0]
    facts, html = g.render_rotation(r)
    from site_pages.patch_post import table_px
    import re
    assert all(table_px(t) <= 415 for t in re.findall(r"<table.*?</table>", html, re.S))      # 12-30 1854: 휴대폰에서 잘림
    assert "2번 중 0번" in facts and "450만 원" in facts and html.count("<table") == 2
    assert g.calc_rotation({k: v[:3] for k, v in s.items() if k != "Z"}, "B", 2020) is None


def test_isa_dist():
    """1-02 생산적금융 ISA: 해마다 사 모은 분배금과 계좌별 세금 - 손으로 셈한 값과 맞는지."""
    import re
    import pandas as pd
    import guide_calcs as g
    from site_pages.patch_post import table_px
    d = pd.to_datetime(["2020-12-30", "2021-12-30", "2022-12-30", "2023-01-05"])
    px = pd.Series([10_000.0, 20_000.0, 25_000.0, 1.0], d)
    dv = pd.Series([500.0, 1000.0, 9999.0], pd.to_datetime(["2021-04-29", "2022-04-28", "2023-01-04"]))
    r = g.calc_isa_dist({"069500": (px, dv), "161510": (px[1:], dv)}, years=2)
    x, = r["rows"]                                # 앞 해 종가가 없는 ETF는 뺌
    assert x["by"] == {2021: 1_000_000, 2022: 3_000_000} and x["value"] == 75_000_000      # 2,000주 → 3,000주
    assert round(x["normal"]) == 616_000 and [round(v) for v in x["isa"]] == [198_000, 0]
    facts, html = g.render_isa_dist(r)
    assert "일반 계좌 62만 원, 기존 ISA 20만 원(서민형 0원)" in facts and "이월 계산식이 그대로" in facts
    big = g.render_isa_dist(g.calc_isa_dist({"069500": (px, dv)}, per_year=60_000_000, years=2))[0]
    assert "마지막 날 평가액 2억 2,500만 원(넣은 돈 1억 2,000만 원)" in big
    assert all(table_px(t) <= 415 for t in re.findall(r"<table.*?</table>", html, re.S))
