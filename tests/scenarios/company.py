"""2026-11-20: 기업 소개 글 자료(ondo/company.py) - 가짜 Yahoo 자료로 사실 글·표가 맞게 나오는지(네트워크 없음)."""
import os, sys
os.chdir(sys.argv[1]); sys.path.insert(0, sys.argv[1])
import pandas as pd
from ondo import company as co
import guide_calcs as gc

assert co.norm("005930") == "005930.KS" and co.norm("aapl") == "AAPL"
assert co.money(3.5e12) == "3.50조 달러" and co.money(9.4e10) == "940억 달러"
assert co.money(1e11, usd_krw=1400) == "1,000억 달러(약 140조 원)", co.money(1e11, usd_krw=1400)
assert co.money(3.0e14, kr=True) == "300.0조 원"

p = co.parse_profile({"longName": "Apple Inc.", "sector": "Technology", "industry": "Consumer Electronics",
                      "fullTimeEmployees": 164000, "marketCap": 3.5e12, "longBusinessSummary": "Apple designs phones.", "country": "N/A"})
assert p["name"] == "Apple Inc." and "country" not in p and p["employees"] == 164000

cols = [pd.Timestamp("2022-09-30"), pd.Timestamp("2023-09-30"), pd.Timestamp("2024-09-30"), pd.Timestamp("2025-09-30")][::-1]
inc = pd.DataFrame([[416e9, 391e9, 383e9, 394e9], [133e9, 123e9, 114e9, 119e9], [112e9, 94e9, 97e9, 100e9]],
                   index=["Total Revenue", "Operating Income", "Net Income"], columns=cols)
fin = co.parse_financials(inc)
assert [f[0] for f in fin] == [2022, 2023, 2024, 2025] and fin[-1][1] == 416e9, fin
assert co.parse_financials(None) == [] and co.parse_financials(pd.DataFrame()) == []

h = pd.DataFrame({"Name": ["NVIDIA", "Apple Inc", "Microsoft"], "Holding Percent": [0.075, 0.068, 0.062]},
                 index=pd.Index(["NVDA", "AAPL", "MSFT"], name="Symbol"))
assert abs(co.weight_in(h, "AAPL") - 6.8) < 1e-9
assert co.weight_in(h, "TSLA") is None and co.weight_in(None, "AAPL") is None
assert co.weight_in([{"symbol": "-", "name": "삼성전자", "weight": 24.5}], "005930.KS", "삼성전자") == 24.5

days = pd.bdate_range("2016-01-04", periods=2500)
vals = [100 + i * 0.05 for i in range(1200)] + [160 - i * 0.2 for i in range(200)] + [120 + i * 0.1 for i in range(1100)]
dd = gc.calc_drawdown(pd.Series(vals, index=days))
facts, html = co.build("AAPL", profile=p, fin=fin, dd=dd, div=None,
                       weights=[("SPY", "SPDR S&P 500", 6.8), ("QQQ", "Invesco QQQ", 8.9)], usd_krw=1400)
for s in ["애플 (Apple Inc., 종목 코드 AAPL, 미국 상장)", "직원 수(정규직): 164,000명", "3.50조 달러(약 4,900조 원)",
          "2025년: 매출 4,160억 달러, 영업이익 1,330억 달러(영업이익률 32.0%)", "최대 낙폭: -", "SPY(SPDR S&P 500): 애플 비중 6.80% → 이 ETF에 100만 원을 넣으면 그중 약 7만 원이 애플 몫",
          "배당 기록이 짧거나 없어", "어느 쪽이 낫다고 판단하지 말 것", "원문에 없는 제품·비중·순위는 쓰지 말 것"]:
    assert s in facts, (s, facts)
assert html.count("<table") == 2 and "ETF로 사면 애플은 얼마나 들어갈까" in html and "8.90%" in html
f2, h2 = co.build("AAPL", profile=p, fin=[], dd=None, div=False, weights=[])
assert "<table" not in h2 and "[배당]" not in f2
assert "애플은 어떤 회사인가" in co.title_seed("AAPL")
c = co.closing_html("AAPL", [("SPY", "x", 6.8)])
assert "AAPL Yahoo Finance" in c and "SPY Yahoo Finance" in c and "매수·매도를 권유하지 않습니다" in c
assert "2020년은 다음 해보다" in co.div_odd_lines({"series": [(2020, 2994), (2021, 1444), (2022, 1444), (2023, 1444), (2024, 1446), (2025, 1668)]}, str)[1]
assert len(co.div_odd_lines({"series": [(2020, 1.0), (2021, 1.1), (2022, 1.2)]}, str)) == 1
# 11-21 꾸준히 늘어난 배당(엔비디아)은 '튄 해'가 아님
assert len(co.div_odd_lines({"series": [(2020, 0.016), (2021, 0.016), (2022, 0.016), (2023, 0.016), (2024, 0.034), (2025, 0.04)]}, str)) == 1
assert len(co.div_odd_lines({"series": [(2021, 1.0), (2022, 1.0), (2023, 3.0), (2024, 1.0)]}, str)) == 2   # 가운데 튄 해는 잡음
print("company ok")
# 11-21 조사 은/는
assert [co.eun(x) for x in ("애플", "엔비디아", "테슬라", "TSMC", "NAVER", "KB금융")] == ["애플은", "엔비디아는", "테슬라는", "TSMC는", "NAVER는", "KB금융은"]
print("josa ok")
# 11-22 배당 없는 회사는 제목 씨앗에서 '배당' 뺌
assert "배당" not in co.title_seed("TSLA", True, False) and "배당" in co.title_seed("AAPL", True, True)
print("title seed div ok")

# 11-21 나라 태그(백로그 95): 회사는 본사 나라, 나라 시장 글은 나라 이름
from ondo.company import country_tag as _ct
assert (_ct("AAPL"), _ct("TSM"), _ct("005930.KS")) == ("미국", "대만", "한국")
import explainer_engine as _xe9
assert _xe9._country_tags("market-japan") == ["일본"] and _xe9._country_tags("dca-vs-lump") == []
print("country tags ok")

# 11-21 SK하이닉스: 마지막 해가 튄 경우 '좋게 나옴' 안내(시작 해 안내로 틀리게 나가던 것)
_o = co.div_odd_lines({"series": [(2020, 1170), (2021, 1540), (2022, 1200), (2023, 1200), (2024, 900), (2025, 2429)]}, str)
assert "2025년은 앞 해보다" in _o[1] and "좋게 나옴" in _o[1] and "나쁘게" not in _o[1], _o
print("odd last year ok")

# 11-22 현대차·SK하이닉스: 연말 몫이 다음 해 2월로 넘어간 해(실제 지급일 기록) - '줄었다'로 읽히지 않게
import pandas as _pd, guide_calcs as _gc
def _divs(rows):
    return _pd.Series([v for _, v in rows], index=_pd.to_datetime([d for d, _ in rows]))
hy = _divs([("2019-06-27", 1000), ("2019-12-27", 3000), ("2020-12-29", 3000), ("2021-06-29", 1000), ("2021-12-29", 4000),
            ("2022-06-29", 1000), ("2022-12-28", 6000), ("2023-06-29", 1500), ("2023-09-26", 1500), ("2024-02-28", 8400),
            ("2024-03-28", 2000), ("2024-06-27", 2000), ("2024-09-27", 2000), ("2025-02-27", 6000), ("2025-05-29", 2500),
            ("2025-08-28", 2500), ("2025-11-27", 2500), ("2026-02-26", 2500)])
assert _gc.year_shifts(hy, 2020, 2025) == [(2023, 2022, 2)], _gc.year_shifts(hy, 2020, 2025)
sk = _divs([("2020-12-29", 1170), ("2021-12-29", 1540)] + [(f"{y}-{m:02d}-28", 300) for y in (2022, 2023) for m in (3, 6, 9, 12)]
           + [("2024-03-28", 300), ("2024-06-27", 300), ("2024-09-27", 300), ("2025-02-27", 1304), ("2025-05-29", 375),
              ("2025-08-28", 375), ("2025-11-27", 375), ("2026-02-26", 1875)])
assert _gc.year_shifts(sk, 2020, 2025) == [(2024, 2023, 2)]
sam = _divs([(f"{y}-{m:02d}-28", 361) for y in range(2019, 2026) for m in (3, 6, 9, 12)])
assert _gc.year_shifts(sam, 2020, 2025) == []
_o = co.div_odd_lines({"series": [(2020, 1170), (2021, 1540), (2022, 1200), (2023, 1200), (2024, 900), (2025, 2429)],
                       "shifts": [(2024, 2023, 2)]}, str)
assert len(_o) == 2 and "해를 넘김" in _o[1] and "2025년 2월" in _o[1] and "좋게 나옴" not in "".join(_o), _o   # 2025는 튄 해로 안 잡힘
print("dividend shift ok")

# 11-21 팔란티어: 100억 달러 미만은 소수 한 자리
assert co.money(1_905_000_000) == "19.1억 달러" and co.money(282_800_000_000) == "2,828억 달러", (co.money(1_905_000_000), co.money(282_800_000_000))
print("small usd money ok")

# 11-22 기획이 판단 기준 배정을 빠뜨려도 코드가 첫 섹션 goal에 넣음(한 섹션에만)
from ondo.writing import desk as _dk
_p = _dk._valid_plan({"sections": [{"heading": f"제목{i}", "goal": "목표"} for i in range(3)]})
assert "판단 기준" in _p["sections"][0]["goal"] and all("판단 기준" not in s["goal"] for s in _p["sections"][1:])
_p = _dk._valid_plan({"sections": [{"heading": "a", "goal": "x"}, {"heading": "b", "goal": "y 판단 기준: z"}, {"heading": "c", "goal": "w"}]})
assert "판단 기준" not in _p["sections"][0]["goal"]
print("criteria assign ok")

# 12-02 T15 분기·기간 수익률·같은 업종 비율
qcols = [pd.Timestamp(x) for x in ("2024-09-30", "2024-12-31", "2025-03-31", "2025-06-30", "2025-09-30")][::-1]
qinc = pd.DataFrame([[102e9, 94e9, 95e9, 124e9, 95e9], [32e9, 28e9, 29e9, 42e9, 29e9]], index=["Total Revenue", "Operating Income"], columns=qcols)
qs = co.parse_quarters(qinc)
assert len(qs) == 5 and qs[-1][1] == 102e9 and co.quarter_label(qs[-1][0]) == "2025년 7~9월" and co.quarter_label(pd.Timestamp("2025-02-28")) == "2024년 12월~2025년 2월"
cl = pd.Series([100 + i * 0.05 for i in range(2600)], index=pd.bdate_range("2016-01-04", periods=2600))
rt = co.calc_returns(cl, cl * 0 + 50)
assert set(rt) == {1, 3, 5} and abs(rt[1][1]) < 1e-9 and rt[1][0] > 0, rt      # 10년은 자료가 모자라 뺌
own = co.ratios({"trailingPE": 35.2, "priceToBook": -3}, fin)
assert own["pe"] == 35.2 and "pb" not in own and round(own["margin"], 1) == 32.0 and own["growth_span"] == "2022~2025"
f3, h3 = co.build("AAPL", profile=p, fin=fin, dd=dd, div=None, weights=[], quarters=qs, rets=rt, bench_name="S&P 500 ETF(SPY)",
                  own=own, peers=[("MSFT", "마이크로소프트", {"margin": 45.0, "year": 2025, "pe": 33.0})])
for s in ["[최근 분기 실적", "2025년 7~9월: 매출 1,020억 달러", "1년 전 같은 분기(2024년 7~9월)보다 매출 +7.4%", "최근 4개 분기 합계(2024년 10월~2025년 9월): 매출 4,150억 달러, 영업이익 1,310억 달러(영업이익률 31.6%)",
          "1년: +", "(같은 기간 S&P 500 ETF(SPY) +0.0%)", "- 애플: 매출 연평균", "PER 35.2배", "- 마이크로소프트: 영업이익률 45.0%(2025년), PER 33.0배", "낫다·싸다·비싸다고 판단하지 말 것"]:
    assert s in f3, (s, f3)
assert "같은 업종 회사 비율 비교" in h3 and "33.0배" in h3
f4, h4 = co.build("AAPL", profile=p, fin=fin, dd=dd, div=None, weights=[], own=own, peers=[])
assert "pb" not in co.ratios({"priceToBook": 72.7, "financialCurrency": "TWD", "currency": "USD"}, [])
assert "비율 비교" not in h4          # 비교 회사가 없으면 표 없음
# 12-02 854: 최고가 날짜·회계연도 다름·ETF 비중 날짜
f5, h5 = co.build("AAPL", profile=p, fin=fin, dd=dict(dd, high_date="2099-01-02"), div=None, weights=[], own=own,
                  peers=[("TM", "도요타", {"margin": 10.9, "year": 2026})])
assert "최고가(2099-01-02) 대비" in f5 and "최고가 날짜는 최대 낙폭의 고점 날짜와 다름" in f5, f5
assert "회계연도가 달라 기간이 다름" in f5 and "10.9% (2026)" in h5, (f5, h5)
f6, _ = co.build("AAPL", profile=p, fin=fin, dd=dd, div=None, weights=[("SPY", "SPDR", 1.73)])
assert "날짜를 붙이지 말 것" in f6 and "자료 받은 날 기준]" not in f6
# 12-02 832: 제목·첫 섹션 = 자료에서 가장 눈에 띄는 대비 하나
t_, l_ = co.company_lead("NVDA", fin=[(2023, 27e9, 4e9, 4e9), (2026, 216e9, 130e9, 120e9)], rets={1: (-12.7, 9.8)},
                         bench_name="S&P 500 ETF(SPY)", own={"growth": 100.0, "growth_span": "2023~2026", "margin": 60.4})
assert t_ == "엔비디아, 매출이 연평균 +100.0% 늘 때 주가는 얼마나 따라왔나" and "-12.7%" in l_["q"] and "매출" in l_["words"], (t_, l_)
t_, l_ = co.company_lead("TSLA", fin=[(2022, 81e9, 13.77e9, 12e9), (2025, 97e9, 4.95e9, 4e9)], rets={1: (20.0, 10.0)},
                         own={"growth": 6.2, "margin": 5.1})
assert "17.0%에서 5.1%로" in t_ and "2022년 17.0%" in l_["q"], (t_, l_)
assert co.company_lead("AAPL") == (None, None)
# 12-02 832 2차: lead에 답할 경로 한 줄(1년 전 → 최고가 → 지금) + 최고가 뒤 분기 실적 없음
_d = pd.bdate_range("2016-12-01", "2026-12-01")
_px = pd.Series(100.0, index=_d)
_px[_d >= pd.Timestamp("2025-12-01")] = 150.0
_px[_d >= pd.Timestamp("2026-10-06")] = 200.0
_px[_d > pd.Timestamp("2026-10-06")] = 131.0
_dd = gc.calc_drawdown(_px)
assert _dd["high_date"] == "2026-10-06" and round(_dd["y1_to_high"], 1) == 33.3, _dd
assert "y1_to_high" not in gc.calc_drawdown(pd.Series(range(500, 0, -1), index=_d[-500:], dtype=float))   # 최고가가 1년보다 앞
_, l_ = co.company_lead("NVDA", fin=[(2023, 27e9, 4e9, 4e9), (2026, 216e9, 130e9, 120e9)], dd=_dd, rets={1: (-12.7, 9.8)},
                        own={"growth": 100.0, "growth_span": "2023~2026", "margin": 60.4},
                        quarters=[(pd.Timestamp("2026-07-31"), 50e9, 30e9)])
assert "+33.3% 올랐다가" in l_["read"][0] and "-34.5%" in l_["read"][0] and "자료에 아직 없음" in l_["read"][1], l_
print("company T15 ok")
