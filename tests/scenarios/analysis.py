"""종목 분석 글(4단계): 시각 자료 서랍 → 기획이 고른 것 검사 → 섹션 뒤 배치 → 온도 띠 → 기록."""
import os, sys, json
os.chdir(sys.argv[1]); sys.path.insert(0, sys.argv[1])
import topic_engine as te, media_engine as me
from ondo.writing import analysis as an, desk
from ondo.media import charts

# 1) 서랍: 빈 자료는 빠지고, 안의 제목 태그는 굵은 글씨로
drawer, html_by_id = an.build_drawer({"basic": "<div><h3>VOO 기본</h3><p>보수 0.03% 배당 1.07%</p></div>",
                                      "backtest": "<div id='c'></div><script>draw()</script>", "risk": "", "fees": "<p> </p>"})
assert [d["id"] for d in drawer] == ["basic", "backtest"], drawer
assert "<h3" not in html_by_id["basic"] and "ondo-figtitle" in html_by_id["basic"]

# 2) 기획이 고른 것 검사: 서랍에 없는 id·중복 버림, 최대 3개, 섹션 번호 범위, 최근 조합 피하기
big = [{"id": i, "name": i, "desc": "d", "fits": "f"} for i in ["basic", "backtest", "competition", "risk", "fees"]]
picks = desk.choose_visuals([{"id": "basic", "after_section": 1}, {"id": "nope", "after_section": 2},
                             {"id": "basic", "after_section": 2}, {"id": "risk", "after_section": 9},
                             {"id": "fees", "after_section": 2}, {"id": "competition", "after_section": 3}], big, 4)
assert [(p["id"], p["after_section"]) for p in picks] == [("basic", 1), ("risk", 4), ("fees", 2)], picks
again = desk.choose_visuals([{"id": "basic", "after_section": 1}, {"id": "risk", "after_section": 2}], big, 4,
                            avoid=[["risk", "basic"]])
assert {p["id"] for p in again} != {"basic", "risk"}, again
assert [p["id"] for p in desk.choose_visuals(None, big, 3)] == ["basic", "backtest"]
print("drawer ok")

# 3) 배치: '섹션 k 뒤' = 다음 <h3> 바로 앞(구분선보다 앞)
DIV = '<div style="width:100%; height:1px; background-color:#ddd; margin:40px 0;"></div>'
body = f"<p>도입</p>{DIV}<h3>A</h3><p>a</p>{DIV}<h3>B</h3><p>b</p>{DIV}<h3>자주 묻는 질문</h3><p>q</p>"
out = an.insert_visuals(body, [{"id": "x", "after_section": 1}, {"id": "y", "after_section": 2}], {"x": "[X]", "y": "[Y]"})
assert out.index("[X]") < out.index(f"{DIV}<h3>B") and out.index("[Y]") < out.index(f"{DIV}<h3>자주"), out
assert out.index("[X]") > out.index("<p>a</p>")
print("placement ok")

# 4) 온도 띠: 숫자만, 판단 문구 없음, 영어 브랜드 글자
strip = charts.thermo_strip({"volatility": 40, "valuation": 60, "fx": 50, "inflation": 30}, "10월 31일")
assert "ONDO MARKET TEMP" in strip and "46°" in strip and "매수" not in strip, strip
assert charts.thermo_strip({}) == ""
assert "매수" not in an.strip_advice("[투자 온도계]\n- 해석: 현재 매수하기에 비교적 좋은 시점입니다.\n[다음]\n- x")
print("thermo ok")

# 5) produce_article: 기획이 고른 자료가 그 섹션 뒤에, 온도 띠는 맨 위, 기록부에 시리즈용 숫자 + 고른 자료
calls = {}
te.get_wordpress_recent_posts = lambda *a, **k: []
te.write_article = lambda **k: calls.update(drawer=k.get("drawer")) or {
    "html": "<h1>VOO 제목</h1><p>도입 문단</p><h3>보수와 배당</h3><p>본문1</p><h3>하락장</h3><p>본문2</p>"
            "<h3>자주 묻는 질문</h3><p>q</p>\n태그: a b",
    "plan": {"slug": "voo", "visuals": [{"id": "backtest", "after_section": 1}]}, "score": 0.9, "issues": [], "clean": True}
te._check_duplicate = lambda *a: False
me.upload_png = lambda p: (None, None)
te._register_article = lambda *a, **k: calls.update(reg=k)
te.publish_to_wordpress = lambda title, body, **k: calls.update(body=body) or (True, "https://ondo99.com/?p=9")
te._telegram_send_message = lambda *a, **k: 1
st, title, url = te.produce_article(kind_label="ETF 분석", title_seed="VOO", facts_text="f", rules=an.ANALYSIS_RULES,
                                    category_label="ETF/종목 분석", article_type="analysis", topic_id="VOO",
                                    drawer=drawer, drawer_html=html_by_id, top_html=strip,
                                    extra_data={"VOO": {"yield": "1.07%"}}, meta={"tickers": ["VOO"]})
b = calls["body"]
assert calls["drawer"] == drawer
assert b.startswith(strip) or b.find("ONDO MARKET TEMP") < b.find("도입 문단"), b[:300]
assert b.find("본문1") < b.find('data-visual="backtest"') < b.find('<h3 id="하락장"'), b
assert 'data-visual="basic"' not in b
reg = calls["reg"]["extra_data"]
assert reg["VOO"]["yield"] == "1.07%" and reg["_meta"]["visuals"] == ["backtest"] and reg["_meta"]["article_type"] == "analysis"
print("analysis article ok")

# 6) 금지 표현은 코드가 막는다(발행 막는 지적), 자료표는 이름표에 기준을 붙이고 빈 값은 뺀다
from ondo.checks import lint
_, iss, _ = lint.fix_and_check("<h1>t</h1><p>VOO는 장기 투자자의 핵심 자산으로 적합합니다. 보수는 업계 최저 수준입니다.</p>\n태그: a")
bad = [i for i in iss if i.startswith("금지 표현")]
assert len(bad) == 3 and lint.blocking(bad) == bad, iss
import types
ea = types.SimpleNamespace(_is_overseas_listed=lambda d: d.get("listing") == "해외 상장", OVERSEAS_ACCOUNT_NOTE="직접 못 삼",
                           TAX_US_DIVIDEND_WITHHOLDING=0.15, TAX_DOMESTIC_DIVIDEND=0.154, OVERSEAS_CG_DEDUCTION=2_500_000,
                           TAX_OVERSEAS_CAPITAL_GAINS=0.22, ISA_TAX_FREE_LIMIT=2_000_000, ISA_SEPARATE_TAX=0.099)
d = {"name": "Vanguard S&P 500 ETF", "listing": "해외 상장", "yield": "1.07%", "expense_ratio": "0.03%", "website": "정보 없음",
     "returns": {"1년": 12.08}, "custom_attractiveness_score": 6.9, "fee_impact_100m_10y": "약 998,204원 (0.1% 포인트 차이로)"}
fs = an.fact_sheet(["VOO"], {"VOO": d}, ea, {"usd_krw": "1,335원"}, [], {"basic": "<p>보수 0.03%</p>"}, "10월 31일")
assert "투자금 1억 원 × 배당수익률 1.07% = 연 배당 약 107만 원 → 세금 약 16만 원" in fs, fs
assert "양도소득세 약 165만 원" in fs and "6.9" not in fs and "정보 없음" not in fs and "basic: 보수 0.03%" in fs
assert "운용보수가 0.1%p 더 높은 ETF와 비교하면 1억 원을 10년 둘 때 차이 약 998,204원" in fs
print("fact sheet + banned ok")

# 7) 작가가 시각 자료 숫자를 베껴 만든 표는 코드가 지운다(직접 쓴 다른 표는 남김). 꾸밈말은 참고만.
fx = []
vis = "해외 직접투자 524,983원 45,949,339원 10.2% 국내 32,707,032원 21,015,443원"
copied = "<p>a</p><table><tr><td>524,983원</td><td>45,949,339원</td><td>32,707,032원</td></tr></table><p>b</p>"
own = "<table><tr><td>2025-12-22</td><td>1.7710</td></tr></table>"
assert "<table" not in lint.drop_copied_tables(copied, [vis], fx) and fx
assert lint.drop_copied_tables(own, [vis], []) == own
_, iss7, _ = lint.fix_and_check("<h1>t</h1><p>막대한 자금을 정교하게 추종합니다.</p>\n태그: a")
assert any("꾸밈말" in i for i in iss7) and not any("꾸밈말" in i for i in lint.blocking(iss7))
print("copied table + puffery ok")

# 2026-11-06: 최대 낙폭의 경과 - 고점·바닥·회복 날짜와 걸린 기간
import pandas as _pd
import etf_auto as _ea
_long = _pd.Series(list(range(100, 130)) + list(range(130, 90, -2)) + list(range(90, 135, 3)),
                   index=_pd.date_range("2022-01-03", periods=30 + 20 + 15, freq="7D"), dtype=float)
m = _ea._drawdown_detail(_long)
assert m["peak"] == "2022-08-01" and m["recovered"] and m["recover_days"] > 0 and m["pct"] < 0, m
from ondo.writing import analysis as _an
st = _an._mdd_story(m)
assert "고점 가격을 되찾음" in st and "재투자 기준" in st, st
m2 = _ea._drawdown_detail(_pd.Series(list(range(100, 140)) + list(range(140, 110, -1)), index=_pd.date_range("2022-01-03", periods=70, freq="7D"), dtype=float))
assert m2["recovered"] is None and "되찾지 못함" in _an._mdd_story(m2), m2
print("mdd recovery ok")

# 2026-11-07: 비교 글 - 같은 기간으로 맞춘 비교(가격 변화·연평균·최대 낙폭·해마다 승패·상관계수)
import numpy as _np
_d = _pd.date_range("2022-01-03", periods=750, freq="B")
_ra = _np.random.default_rng(1).normal(0.0004, 0.01, 750)
_A = _pd.Series(100 * _np.cumprod(1 + _ra), index=_d)
_B = _pd.Series(100 * _np.cumprod(1 + _ra * 1.5 + 0.0001), index=_d[0:]).iloc[100:]     # B는 늦게 상장
blk = _an.same_period_block(["VOO", "QQQ"], {"VOO": _A, "QQQ": _B})
assert blk.startswith("[같은 기간 비교") and _d[100].strftime("%Y-%m-%d") in blk and "더 오른 해" in blk and float(blk.split("상관계수 ")[1][:4]) >= 0.9, blk
assert _an.same_period_block(["VOO"], {"VOO": _A}) == ""
assert not _an.is_twin(blk), blk          # 1.5배로 움직이는 두 상품은 쌍둥이 아님
assert "[이 비교의 답 - 도입 첫 문단에 한 번]" in blk and "[판단 기준 - 본문 섹션 하나에 한 번" in blk and "%p 덜 올랐고" in blk, blk   # 12-08 1247
_U = _pd.Series(_np.linspace(100, 250, 750), index=_d); _D = _pd.Series(_np.concatenate([_np.linspace(100, 160, 375), _np.linspace(160, 50, 375)]), index=_d)
_blk2 = _an.same_period_block(["XLE", "BAT"], {"XLE": _U, "BAT": _D})
assert "맞바꿈이 없었음" in _blk2 and "덜 받은 몫" not in _blk2, _blk2   # 12-13 1460: 한쪽이 둘 다 앞서면 조건문 대신
print("same period ok")
# 2026-11-08: 거의 같이 움직이는 두 상품(같은 지수 다른 운용사)은 쌍둥이 표시 → 필수 질문을 바꿈
_T = _A * (1 + _np.random.default_rng(2).normal(0, 0.0003, 750))
blk2 = _an.same_period_block(["360750.KS", "360200.KS"], {"360750.KS": _A, "360200.KS": _T})
assert _an.is_twin(blk2) and "거의 같이 움직였다" in blk2 and "판단 기준" not in blk2, blk2
assert "comparison_twin" in _an.MUST_ANSWER and any("억지로 차이를 만들지" in q for q in _an.MUST_ANSWER["comparison_twin"])
print("twin comparison ok")
# 2026-12-02 1136: 3종 비교는 셋 다 같은 기간으로(앞 둘만 비교해 셋째가 빠졌음), 셋째가 너무 늦게 상장하면 앞 둘로
_C = _A.iloc[200:] * 1.01
blk3 = _an.same_period_block(["A1", "B1", "C1"], {"A1": _A, "B1": _B, "C1": _C})
assert "3개 ETF" in blk3 and "- C1:" in blk3 and _d[200].strftime("%Y-%m-%d") in blk3 and "A1·C1" in blk3 and not _an.is_twin(blk3), blk3
_late = _A.iloc[-50:]
blk4 = _an.same_period_block(["A1", "B1", "C1"], {"A1": _A, "B1": _B, "C1": _late})
assert "- C1:" not in blk4 and "- B1:" in blk4 and "두 ETF" in blk4, blk4
print("three-way comparison ok")
# 2026-11-08: 국내 ETF 보수 - 네이버 모바일 종목 자료(JSON)에서 key/value 묶음을 모두 모음
_js = {"totalInfos": [{"code": "nav", "key": "NAV", "value": "24,708.04"}, {"code": "fundPay", "key": "펀드보수", "value": "0.007%"},
                      {"code": "etfBaseIdx", "key": "기초지수", "value": "S&P 500"}], "other": {"deep": [{"key": "시총", "value": "10조"}]}}
_pp = _ea._naver_kr_pairs(_js)
assert _pp["펀드보수"] == "0.007%" and _pp["기초지수"] == "S&P 500" and _pp["시총"] == "10조", _pp
# 12-29 1801: 보수는 totalFee(총보수)가 '펀드보수'보다 먼저, totalFee가 없으면 있던 값
class _R:
    status_code = 200
    def __init__(self, extra): self._j = dict(_js, **extra)
    def json(self): return self._j
_g0 = _ea.requests.get
try:
    _ea.requests.get = lambda *a, **k: _R({"etfKeyIndicator": {"totalFee": 0.0047}})
    assert _ea._naver_kr_info("433330")["펀드보수"] == "0.0047%"
    _ea.requests.get = lambda *a, **k: _R({})
    assert _ea._naver_kr_info("433330")["펀드보수"] == "0.007%"
finally:
    _ea.requests.get = _g0
print("naver kr pairs ok")

# 2026-11-08 운용사 비교 재시험: 쌍둥이 비교엔 '고를 때 남는 차이'(보수 원화 차이·거래대금·세금 같음)를 코드가 주고, 상장일 CAGR·0.1%p 가정은 뺌
import types as _ty
_ea = _ty.SimpleNamespace(_is_overseas_listed=lambda d: False, OVERSEAS_ACCOUNT_NOTE="x", TAX_US_DIVIDEND_WITHHOLDING=0.15,
                          TAX_DOMESTIC_DIVIDEND=0.154, OVERSEAS_CG_DEDUCTION=2_500_000, TAX_OVERSEAS_CAPITAL_GAINS=0.22,
                          ISA_TAX_FREE_LIMIT=2_000_000, ISA_SEPARATE_TAX=0.099)
_c = {"360750.KS": {"name": "TIGER", "expense_ratio": "0.007%", "trade_value": "7,188억", "listing": "국내 상장", "index": "S&P 500",
                    "cagr": 0.12, "fee_impact_100m_10y": "996,140원"},
      "360200.KS": {"name": "ACE", "expense_ratio": "0.005%", "trade_value": "1,200억", "listing": "국내 상장", "index": "S&P 500",
                    "cagr": 0.13, "fee_impact_100m_10y": "995,960원"}}
tb = _an.twin_choice_block(["360750.KS", "360200.KS"], _c, _ea)
assert "보수 360750 약 700원, 360200 약 500원 → 차이 약 200원" in tb and "10년이면 약 2,000원" in tb, tb
assert "360750이 약 6.0배(코드 계산)" in tb and "기초지수(S&P 500)가 같아" in tb and "세금 섹션을 따로 만들지 말고" in tb, tb
assert _an._won_amount("7,188억") == 7.188e11 and _an._won_amount("3.2조") == 3.2e12 and _an._won_amount("") is None
_orig = _an.same_period_block
_an.same_period_block = lambda pair, closes=None: f"[같은 기간 비교]\n- {_an.TWIN_MARK}: 거의 같이 움직였다"
fs = _an.fact_sheet(["360750.KS", "360200.KS"], _c, _ea, {}, [], {}, "11월 08일")
assert "[두 ETF를 고를 때 남는 차이" in fs and "연평균 수익률" not in fs and "0.1%p 더 높은" not in fs, fs
assert "매매차익 세금 예시" not in fs and "금융소득종합과세" not in fs and "- 계좌:" not in fs and "세금·계좌 조건" in fs, fs
_an.same_period_block = lambda pair, closes=None: "[같은 기간 비교]\n- 차이 큼"
fs2 = _an.fact_sheet(["360750.KS", "360200.KS"], _c, _ea, {}, [], {}, "11월 08일")
assert "[두 ETF를 고를 때 남는 차이" not in fs2 and "연평균 수익률" not in fs2, fs2   # 12-08 1247: 쌍둥이 아니어도 같은 기간 비교가 있으면 종목별 CAGR 뺌
# 11-10: CAGR은 최근 5년 창으로 재므로 이름표도 그 기간대로('상장 이후 2010-09-07부터'로 잘못 붙어 VOO 글이 틀리게 씀)
assert _an.cagr_label({"cagr_years": 5.0, "inception_date": "2010-09-07"}).startswith("최근 5년 연평균"), _an.cagr_label({"cagr_years": 5.0})
assert "약 2.3년치" in _an.cagr_label({"cagr_years": 2.3}) and "직접 비교 금지" in _an.cagr_label({"cagr_years": 2.3})
_c2 = {"498400.KS": {"name": "커버드콜", "expense_ratio": "0.39%", "index": "코스피 200 타겟 15% 위클리 커버드콜 지수", "listing": "국내 상장",
                    "cagr": 0.45, "fee_impact_100m_10y": "961,093원"},
       "069500.KS": {"name": "KODEX 200", "expense_ratio": "0.15%", "index": "코스피 200", "listing": "국내 상장", "cagr": 0.18}}
fs3 = _an.fact_sheet(["498400.KS", "069500.KS"], _c2, _ea, {}, [], {}, "12월 08일")
# 12-08 1247 3차: 쌍둥이 아닌 비교 - 0.1%p 가정 예시 빼고 실제 보수 차이·'기초지수가 다름' 줄
assert "0.1%p 더 높은" not in fs3 and "차이 약 24,000원" in fs3 and "기초지수가 다름" in fs3 and "연평균 수익률" not in fs3, fs3
_an.same_period_block = _orig
print("twin choice block ok")
# 11-10: 시뮬레이션 상자가 서랍에 있으면 '1,000만 원을 한 번에 넣었다면' 줄은 뺌(같은 뜻 숫자 두 개)
_c1 = {"VOO": dict(_c["360750.KS"], simulated_result="5년 전 1,000만 원 투자 시 현재 가치 약 1,741만 원")}
_fs_a = _an.fact_sheet(["VOO"], _c1, _ea, {}, [], {"scenario": "<p>CAGR 11.7% 1,000만원 5년</p>"}, "11월 10일")
_fs_b = _an.fact_sheet(["VOO"], _c1, _ea, {}, [], {}, "11월 10일")
assert "한 번에 넣었다면" not in _fs_a and "한 번에 넣었다면" in _fs_b, _fs_b
print("scenario dedupe ok")
# 11-11(6-10): 사실 자료 이름표에는 명령문을 두지 않음(검토가 판정 규칙으로 읽음) - 안내는 ANALYSIS_RULES(작가 전용)로
import re as _re2
_cmd = [l for l in _fs_b.split("\n") if _re2.search(r"하세요|마세요|말 것|볼 것|쓰지 말|설명할 것|그대로 인용", l)]
assert not _cmd, _cmd
print("no command labels ok")

# 2026-11-09: 배당 같은 시기 비교 - 1년 전 같은 시기 대비, 지급 횟수가 같을 때만 1년 합계 비교
import pandas as _pd
from ondo.etf.data import _dividend_yoy
_idx = _pd.to_datetime(["2025-03-27", "2025-06-27", "2025-09-26", "2025-12-22", "2026-03-27", "2026-06-26", "2026-09-28"])
_y = _dividend_yoy(_pd.Series([1.81, 1.74, 1.74, 1.77, 1.87, 1.96, 1.82], index=_idx))
assert "1년 전 같은 시기(2025-09-26 1.7400) 대비 +4.60%" in _y and "합계" not in _y, _y      # 그 전 1년이 3회뿐 → 합계 비교 안 함
_idx2 = _pd.to_datetime(["2024-12-20", "2025-03-27", "2025-06-27", "2025-09-26", "2025-12-22", "2026-03-27", "2026-06-26", "2026-09-28"])
_y2 = _dividend_yoy(_pd.Series([1.70, 1.81, 1.74, 1.74, 1.77, 1.87, 1.96, 1.82], index=_idx2))
assert "최근 1년 배당 합계 7.4200는 그 전 1년 6.9900 대비 +6.15%" in _y2, _y2
assert _dividend_yoy(_pd.Series([1.0, 1.1], index=_idx[:2])) == ""
assert "최근 8회 지급 중 직전 회차보다 줄어든 적 2회" in _y2, _y2      # 1.81→1.74, 1.96→1.82 (같은 값은 안 셈)
assert "줄어든 적" not in _y                                            # 7회뿐이면 안 셈
print("dividend yoy ok")
# 11-18 백로그 16: 기간 수익률 이상값 경고(막지 않고 기록만)
from ondo.etf.data import return_anomalies
assert return_anomalies({"1개월": 1.234, "3개월": 1.2341, "6개월": 5, "1년": 95}, "X") == ["X 1개월·3개월 수익률이 똑같이 +1.23%", "X 1년 수익률 +95.00% - 분할·합병 반영 여부 확인"]
assert return_anomalies({"1개월": 1, "3개월": 2, "1년": 10}) == [] and return_anomalies({}) == []

# 11-12 백로그 35) 분석 자료에 뉴스 제목을 넣지 않음(제목만으로 뜻 없는 인용 문장이 생김) - 출처 상자에는 남음
_fs_n = _an.fact_sheet(["VOO"], _c1, _ea, {}, [{"title": "VOO가 현명한 투자처인 이유", "source": "TradingKey", "url": "https://x"}], {}, "11월 12일")
assert "TradingKey" not in _fs_n and "관련 뉴스" not in _fs_n, _fs_n
assert "TradingKey" in _an.closing_html([{"title": "t", "source": "TradingKey", "url": "https://x"}])
print("analysis no news in facts ok")

# 12-04 비교 짝 지역 어긋남 2회(EFA↔0273T0, 0173Y0 미국AI광통신↔EEM 신흥국) → 지역이 다르면·테마 ETF면 짝 안 함
from ondo.etf import selection as _sel
_sel._DYNAMIC_UNIVERSE.update({"0173Y0.KS": {"theme": "해외 주식", "group": "TIGER 미국AI광통신", "name": "TIGER 미국AI광통신"}})
_sel.load_dynamic_kr_etfs = lambda *a, **k: _sel._DYNAMIC_UNIVERSE
_sel._long_enough = lambda t, rows=250: True
_sel._last_written_dates_by_group = lambda: {}
assert _sel._region("EEM") == "EM" and _sel._region("XLK") == "US" and _sel._region("GLD") is None
assert _sel._region("0173Y0.KS") == "US" and _sel._unclassified("0173Y0.KS") and not _sel._unclassified("360750.KS")
assert _sel._find_comparison_partner("0173Y0.KS") == []
for _ in range(30):
    for _p in _sel._find_comparison_partner("EEM"):
        assert _sel._region(_p) in ("EM", None), _p
print("comparison region ok")

# 12-08 498400: 시나리오 CAGR은 배당 재투자 기준 → 배당을 또 더하지 않음, 국내 커버드콜은 세금 금액 계산 안 함
import re as _re
from ondo.etf.visuals import _add_scenario_analysis
def _net(h):
    return int(_re.search(r"5년 후 총 순수익.*?약 (-?[\d,]+)만원", h, _re.S).group(1).replace(",", ""))
_g = round((10_000_000 * 1.1 ** 5 - 10_000_000) / 10000)
_h = _add_scenario_analysis({"360750.KS": {"yield": "10.00%", "cagr": 0.10, "cagr_years": 5.0, "name": "TIGER 미국S&P500"}}, ["360750.KS"])
assert _net(_h) <= _g, _h
_h = _add_scenario_analysis({"498400.KS": {"yield": "20.00%", "cagr": 0.10, "cagr_years": 5.0, "name": "KODEX 200타겟위클리커버드콜"}}, ["498400.KS"])
assert "과세 비중은 달마다 운용사 공지" in _h and abs(_net(_h) - _g) <= 1, _h

# 12-16) 글 끝 뉴스 출처는 본문이 매체·제목을 말할 때만 남김(1530 안 쓴 기사 6건)
import topic_engine as _te
_c = _an.closing_html([{"title": "기사 제목 하나", "source": "딜사이트", "url": "https://x"},
                       {"title": "다른 기사", "source": "스마트투데이", "url": "https://y"}], ["JEPI"])
_k = _te.cited_news_only(_c, "<p>딜사이트 보도에 따르면</p>")
assert "딜사이트" in _k and "스마트투데이" not in _k and "Yahoo" in _k, _k
_k = _te.cited_news_only(_c, "<p>없음</p>")
assert "<ul" not in _k and "JEPI" in _k, _k
print("cited news ok")


# 12-16) 성적표 사람 방문 추정: 운영자(wordpress.com 유입)·참여 0 봇은 빼고 참여 세션만
from site_pages.weekly_report import people_rows
assert people_rows([("my.wordpress.com", [23, 20]), ("(direct)", [25, 0]), ("bing", [1, 1]), ("google", [3, 2])]) == (3, 3)
print("people rows ok")

# 12-17) IVV vs 360750: 해외 상장 분류명은 지수 아님 → '지수 다름' 금지·같은 지수 줄 / 달러·원화 섞이면 원화 환산 / nan 숫자 없음
from ondo.writing import analysis as _A
_cache = {"IVV": {"listing": "해외 상장", "index": "Large Blend", "name": "iShares Core S&P 500 ETF", "description": "tracks the S&P 500", "expense_ratio": "0.03%"},
          "360750.KS": {"listing": "국내 상장", "index": "S&P 500", "name": "TIGER 미국S&P500", "expense_ratio": "0.07%"}}
_b = _A.compare_basics_block(["IVV", "360750.KS"], _cache)
assert "기초지수가 다름" not in _b and "두 ETF 모두 'S&P 500'" in _b, _b
assert _A._pct(float("nan")) is None
import pandas as _pd, numpy as _np
_ix = _pd.bdate_range("2024-01-01", periods=300)
_usd = _pd.Series(_np.linspace(100, 110, 300), index=_ix)
_krw = _pd.Series(_np.linspace(1000, 1210, 300), index=_ix)
_fx = _pd.Series(_np.linspace(1000, 1100, 300), index=_ix)
_s = _A.same_period_block(["IVV", "360750.KS"], {"IVV": _usd.copy(), "360750.KS": _krw, "KRW=X": _fx})
assert "원화로 바꾼 값" in _s and "IVV: 이 기간 수익률(분배금 재투자) +21.0%" in _s, _s
_s = _A.same_period_block(["IVV", "360750.KS"], {"IVV": _usd.copy(), "360750.KS": _krw, "KRW=X": None})
assert "환율이 섞임" in _s and "구조(담은 것" not in _s, _s
print("fx mix ok")
# 12-17 1558: 원화·달러 섞인 위기 상자는 달러 쪽 낙폭 기준을 적음, 같은 기간 비교엔 연평균 없음
from ondo.etf import visuals as _vis
_r = _vis._add_risk_scenarios({"IVV": {"mdd": "-24.53%"}, "360750.KS": {"mdd": "-19.63%"}})
_r = _r[0] if isinstance(_r, tuple) else _r
assert _r.count("달러 가격 기준") == 1, _r
_r = _vis._add_risk_scenarios({"069500.KS": {"mdd": "-20%"}, "360750.KS": {"mdd": "-19%"}})
assert "달러 가격 기준" not in (_r[0] if isinstance(_r, tuple) else _r)
assert "연평균 +" not in _s and "연평균 -" not in _s, _s
_r = _vis._add_risk_scenarios({"132030.KS": {"mdd": "-38.80%"}, "411060.KS": {"mdd": "-44.13%"}, "GLD": {"mdd": "-20%"}})
_r = _r[0] if isinstance(_r, tuple) else _r
assert _r.count("<tr") == 4 and "min-width" not in _r and _r.count("달러 가격 기준") == 1, _r   # 12-27 1739: 셋이면 한 줄에 하나
print("risk basis ok")
# 12-17: 표지 거절은 저장소 경로로 줘도 기록 경로와 맞춤
import inspect as _insp
from ondo.media import art_auto as _aa
assert 'split("lab/art/pool/")' in _insp.getsource(_aa.reject)
print("reject path ok")
