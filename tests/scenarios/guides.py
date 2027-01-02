"""2026-11-08: 기초 가이드 계산(guide_calcs.py) - 가짜 가격으로 숫자가 맞는지, 표·자료 글이 만들어지는지."""
import os, sys
os.chdir(sys.argv[1]); sys.path.insert(0, sys.argv[1])
import pandas as pd
import guide_calcs as gc

days = pd.bdate_range("2021-01-04", periods=1300)

# 1) 총보수: 0.1%p 차이, 수익 5% 가정, 10년
r = gc.calc_expense({"A": 0.03, "B": 0.13, "C": None})
assert [x[0] for x in r["rows"]] == ["A", "B"], r
a10 = 10_000_000 * (1.05 * (1 - 0.0003)) ** 10
b10 = 10_000_000 * (1.05 * (1 - 0.0013)) ** 10
assert abs(r["rows"][0][2][(5.0, 10)] - a10) < 1 and abs(r["rows"][1][2][(5.0, 10)] - b10) < 1
f, v = gc.render_expense(r)
assert f"10년 뒤 B 쪽이 {gc._won(a10 - b10)} 적음" in f and "<table" in v and "가상의 예(실제 상품 아님): 총보수만 0.1%p 다른 두 ETF" in f and "보수 차이 0.1%p" in f and "최종 금액의 약 1.0%" in f, f
assert gc.calc_expense({"A": 0.03}) is None
print("expense ok")

# 2) 레버리지: 매일 +1%/-1% 번갈아 → 기초는 거의 제자리, 3배는 손실
base = pd.Series([100.0], index=days[:1])
vals = [100.0]
for i in range(1, len(days)):
    vals.append(vals[-1] * (1.01 if i % 2 else 0.99))
base = pd.Series(vals, index=days)
lev = [100.0]
for i in range(1, len(days)):
    lev.append(lev[-1] * (1 + 3 * (vals[i] / vals[i - 1] - 1)))
lev = pd.Series(lev, index=days)
r = gc.calc_leverage(base, lev)
w1 = r["windows"][0]
assert w1["label"] == "1년" and w1["lev"] < w1["naive"] and w1["lev"] < 0, w1
assert abs(r["flat_example"]["lev"] - ((1.3) * (1 - 3 * (1 - 1 / 1.1)) - 1) * 100) < 1e-9
f, v = gc.render_leverage(r, "QQQ", "TQQQ")
assert "제자리가 아님" in f and "TQQQ 실제" in v and f.count("연 변동성") == 1, f
print("leverage ok")

# 3) 적립식 vs 거치식: 꾸준히 오르면 거치식이 이김, 떨어졌다 회복하면 적립식이 이김
months = pd.date_range("2021-01-31", periods=61, freq="ME")
up = pd.Series([100 * 1.01 ** i for i in range(61)], index=months)
r = gc.calc_dca(up)
assert r["lump"] > r["dca"] and r["wins"]["lump"] == 61 - 12 and r["wins"]["dca"] == 0, r
v_shape = pd.Series([100 - 4 * i if i <= 12 else 52 + 4 * (i - 12) for i in range(26)], index=months[:26])
r2 = gc.calc_dca(v_shape)
assert r2["dca"] > r2["lump"], r2
f, v = gc.render_dca({"SPY": r, "QQQ": None})
assert "구간 49개 중 거치식 수익률이 더 높았던 구간 수: SPY 49개" in f and "<table" in v and f.count("SPY") == 4, f
assert gc._won_month(12_000_000, 59) == "약 20.3만 원(1,200만 원 ÷ 59번)" and gc._won_month(12_000_000, 60) == "20만 원"
print("dca ok")

# 4) 최대 낙폭: 100 → 60(-40%) → 100 회복
px = pd.Series([100.0] * 50 + [100 - i for i in range(1, 41)] + [60 + i for i in range(1, 41)] + [101.0] * 20,
               index=days[:150])
d = gc.calc_drawdown(px)
assert round(d["pct"], 1) == -40.0 and d["recovered"] and d["recover_days"] > 0, d
f, v = gc.render_drawdown({"QQQ": d, "TLT": dict(d, pct=-48.0, recovered=None, recover_days=None)})
assert "1,000만 원 → 600만 원" in v and "아직 못 되찾음" in v and f.index("TLT") < f.index("QQQ"), f
assert "하락 기간(고점에서 바닥까지" in f and "회복 기간(바닥에서" in f and f.count("TLT") == 5, f
print("drawdown ok")

# 5) 배당: 해마다 10% 증가, 가격 그대로 → 연평균 +10%
divs = pd.Series([1.0 * 1.1 ** (y - 2016) / 4 for y in range(2016, 2026) for _ in range(4)],
                 index=[pd.Timestamp(f"{y}-{m:02d}-15") for y in range(2016, 2026) for m in (3, 6, 9, 12)])
divs = pd.concat([divs, pd.Series([0.5], index=[pd.Timestamp("2026-03-15")])])
close = pd.Series(50.0, index=pd.bdate_range("2016-01-04", "2026-11-06"))
r = gc.calc_dividend(divs, close)
assert r["y1"] == 2025 and abs(r["cagr"] - 10.0) < 1e-6 and abs(r["yield_now"] - r["div1"] / 50 * 100) < 1e-9, r
assert r["yoc"] and r["px_then_date"].startswith("2021"), r
f, v = gc.render_dividend({"SCHD": r, "VYM": dict(r, cagr=3.0)})
assert "연평균 +10.0%" in f and "매입가의" in f and "<table" in v
# 11-11(6-9): 증가율 높은 쪽(DGRO)이 매입가 대비 배당률은 낮으면 '순위가 엇갈리는 짝'을 사실로 줌
_rd = dict(r, cagr=7.1, div0=1.03, div1=1.45, yoc=3.28); _rv = dict(r, cagr=3.8, div0=2.91, div1=3.50, yoc=3.87)
_f2, _ = gc.render_dividend({"DGRO": _rd, "VYM": _rv})
assert "순위가 엇갈리는 짝" in _f2 and "DGRO는 5년 연평균 배당 증가율(+7.1%)이 VYM(+3.8%)보다" in _f2 and "VYM 3.22%" in _f2, _f2
_f3, _ = gc.render_dividend({"SCHD": r, "VYM": dict(r, cagr=3.0)})
assert "순위가 엇갈리는" not in _f3 and "설명하세요" not in _f3
print("dividend ok")

# 6) 커버드콜: 가격은 제자리, 분배금 재투자하면 +10%
p = pd.Series(100.0, index=days[:300])
t = pd.Series([100 * 1.10 ** (i / 299) for i in range(300)], index=days[:300])
w = gc.calc_total_vs_price(p, t)
assert w[0]["label"] == "1년" and abs(w[0]["price"]) < 1e-9 and w[0]["income"] > 0, w
f, v = gc.render_covered({"JEPI": w, "QQQ": w})
assert "분배금이 보탠 몫" in f
print("covered ok")

# 7) 환헤지: 달러 +10%, 환율 +5% → 환노출 +15.5%
u = pd.Series([100 * 1.10 ** (i / 299) for i in range(300)], index=days[:300])
fx = pd.Series([1300 * 1.05 ** (i / 299) for i in range(300)], index=days[:300])
hk = pd.Series([10000 * 1.08 ** (i / 299) for i in range(300)], index=days[:300])
r = gc.calc_fx_hedge(u, fx, hk)
assert abs(r["krw_unhedged"] - ((1.10 ** (252 / 299)) * (1.05 ** (252 / 299)) - 1) * 100) < 1e-6, r
f, v = gc.render_fx_hedge(r, "GLD(금)", "KODEX 골드선물(H)")
assert "두 방식 차이" in f and "<table" in v
print("fx hedge ok")

# 계산이 없는 주제는 빈 결과, 인터넷 실패도 빈 결과(글은 가격 그래프만으로 진행)
_acf, _act = gc.guide_facts("tax-accounts", {})
assert "900만 원" in _acf and "135만 원" in _acf and "9,000,000" not in _acf and "law.go.kr" in _act and "세금 계산표" not in _acf
assert "1년에 넣을 수 있는 돈: 2,000만 원" in _acf and "13.2%" in _acf   # 1-02 법령 원문으로 확인해 '확인 못 함'에서 규칙으로 옮김
import ondo.account_rules as _ar
assert _ar.UNCONFIRMED and all(u in _acf for u in _ar.UNCONFIRMED)   # 아직 확인 못 한 것은 자료에 '쓰지 말 것'으로 그대로 보임
gc._hist = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("no net"))
assert gc.guide_facts("leverage-decay", {}) == ("", "")
print("guide fallback ok")
# 2026-11-08 사람 눈 읽기에서 발견: 수익률끼리의 차이는 %p, 계산표가 있으면 종목 자료의 '1년 수익률'은 뺌(한 글에 두 기준 금지)
f, _ = gc.render_leverage(gc.calc_leverage(base, lev), "QQQ", "TQQQ")
assert "실제와 차이" in f and "%p" in f.split("실제와 차이")[1].split("\n")[0], f
import re as _re
line = "- QQQ (x): 해외 상장, 운용보수 0.2%, 1년 수익률 8.11%, 최대 낙폭(5년) -35%"
assert _re.sub(r", 1년 수익률 -?[\d.]+%", "", line) == "- QQQ (x): 해외 상장, 운용보수 0.2%, 최대 낙폭(5년) -35%"
import explainer_engine as _xe
_ln = "- TLT (x): 해외 상장, 운용보수 0.15%, 1년 수익률 -5.03%, 상장 이후 연평균(CAGR, 상장일이 달라 종목끼리 직접 비교하면 안 됨) 2.1%, 최대 낙폭(5년) -43.70%"
assert _xe.drop_overlapping_metrics(_ln, "- 최근 5년 최대 낙폭: TLT -50.0%") == "- TLT (x): 해외 상장, 운용보수 0.15%, 1년 수익률 -5.03%"
assert _xe.drop_overlapping_metrics(_ln, "- 최근 1년: 수익률 +5.8%") == "- TLT (x): 해외 상장, 운용보수 0.15%, 최대 낙폭(5년) -43.70%"
print("units and single 1y basis ok")
# 2026-11-08: 계산 자료에 판단·권유 말('유리', '더 나았던')을 쓰지 않음 - 작가가 그대로 가져가 정책 지적을 받음
import inspect as _insp
_src = _insp.getsource(gc)
assert "유리해지는" not in _src and "더 나았던" not in _src
print("no judgement words in calc data ok")

# 2026-11-08: 배당 주제가 아니면 배당 숫자도 뺌(상관없는 문단에 끼워 넣지 않게)
_ln2 = "- SPY (x): 해외 상장, 운용보수 0.09%, 배당수익률 1.03%, 배당성장률 4.54%, 환율 영향 있음"
assert _xe.drop_overlapping_metrics(_ln2, "x") == "- SPY (x): 해외 상장, 운용보수 0.09%, 환율 영향 있음"
assert _xe.drop_overlapping_metrics(_ln2, "x", keep_dividend=True) == _ln2
# 11-20: 계산표가 배당률을 따로 계산했으면 Yahoo 배당수익률은 뺌(한 글에 3.07%·3.04% 두 개)
assert _xe.drop_overlapping_metrics(_ln2, "지금 가격 기준 배당률 3.04%", keep_dividend=True) == \
    "- SPY (x): 해외 상장, 운용보수 0.09%, 배당성장률 4.54%, 환율 영향 있음"
print("dividend metrics only for dividend topics ok")
# 11-10: 새 이름표(최근 1년 배당 합계 증가율)도 배당 주제가 아니면 뺌
import explainer_engine as _ee3
_o3 = _ee3.drop_overlapping_metrics("- SPY (x): 해외 상장, 배당수익률 1.03%, 최근 1년 배당 합계 증가율(전년 대비) 4.54%, 환율 영향 있음", "")
assert "증가율" not in _o3 and "배당수익률" not in _o3, _o3
print("dividend label drop ok")

# 11-21: 파킹형 ETF 계산 - 1년 수익률·흔들림, 내린 날이 없으면 '없음'(양수 '가장 크게 내린 하루' 금지), 예금 금리는 없다고 적음
import pandas as _pdp, numpy as _npp, guide_calcs as _gp
_ix = _pdp.bdate_range("2024-08-01", "2026-11-20")
_cp = _pdp.Series(10000 * (1 + 0.03 / 252) ** _npp.arange(len(_ix)), index=_ix)
_rp = _gp.calc_parking(_cp)
assert 2.5 < _rp["r1"] < 3.5 and _rp["neg_months"] == 0 and _rp["worst_day"] > 0, _rp
_fp, _tp = _gp.render_parking({"459580.KS": _rp}, {"459580.KS": "KODEX CD금리액티브(합성)"})
assert "내린 날 없음" in _fp and "가장 크게 내린 하루" not in _fp and "금리 숫자는 이 자료에 없음" in _fp, _fp
assert _gp.calc_parking(_cp[:30]) is None
print("parking calc ok")
# 11-21: 세금 계산표는 세금 가이드 전용 - 파킹형(865)에 같은 표가 들어가 공개 글과 겹침
import explainer_engine as _xe8
assert _xe8.TAX_TABLE_TOPICS == {"overseas-vs-domestic-tax"}
print("tax table only for tax topics ok")
# 11-22: 나라 시장 글 끝에 세계 주식시장 지도 링크
assert "world-stock-markets" in _xe8._map_link("market-india") and _xe8._map_link("dca-vs-lump") == ""
print("market map link ok")
