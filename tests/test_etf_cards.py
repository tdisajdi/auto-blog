"""12-22 임시글 1658(385720): 국내 주식 ETF 카드에 빈 값·해외 환율 안내·'배당 0만원'이 나간 것."""
import ast
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _func(name):
    """etf 묶음은 .env 없이는 못 부르므로 함수만 떼어 실행."""
    tree = ast.parse(open(os.path.join(ROOT, "ondo/etf/visuals.py"), encoding="utf-8").read())
    node = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name]
    env = {"_build_advanced_sections": lambda *a, **k: "", "_is_overseas_listed": lambda d: False, "TAX_DOMESTIC_DIVIDEND": 0.154, "TAX_US_DIVIDEND_WITHHOLDING": 0.15}
    exec(compile(ast.Module(body=node, type_ignores=[]), "visuals", "exec"), env)
    return env[name]


def test_sector_card():
    f = _func("_add_sector_deep_analysis")
    kr = f({"385720.KS": {"sector": "정보 없음", "industry": "정보 없음", "fx_exposure": "없음 (국내 상장, 국내 자산)"}}, {"usd_krw": "1,341원"})
    assert "정보 없음" not in kr and "환율 노출" not in kr and "전망" not in kr
    us = f({"QQQ": {"sector": "Large Growth", "industry": "정보 없음", "fx_exposure": "환노출"}}, {"usd_krw": "1,341원"})
    assert "Large Growth</strong>" in us and "1,341원" in us


def test_no_dividend_record():
    f = _func("_add_scenario_analysis")
    base = {"cagr": 0.12, "cagr_years": 5.0, "name": "TIME 코스피액티브"}
    assert "자료에 지급 기록 없음" in f({"385720.KS": dict(base)}, [])
    h = f({"385720.KS": dict(base, **{"yield": "2.00%"})}, [])
    assert "자료에 지급 기록 없음" not in h and "약 100만원" in h


def test_holdings_named_for_each_etf():
    """12-23 1698: 비교 글에서 보유 종목 표가 첫 ETF 것만 이름 없이 나와 세 ETF 것처럼 쓰임 → ETF마다 이름과 함께."""
    f = _func("_add_sector_deep_analysis")
    h = [{"symbol": "005380", "name": "현대차", "weight": 15.56}]
    g = [{"symbol": "000270", "name": "기아", "weight": 24.9}]
    out = f({"091180.KS": {"name": "KODEX 자동차", "fx_exposure": "없음", "top_holdings": h},
             "138540.KS": {"name": "TIGER 현대차그룹플러스", "fx_exposure": "없음", "top_holdings": g}}, {"usd_krw": "1,341원"})
    assert "KODEX 자동차(091180) 상위 5대" in out and "TIGER 현대차그룹플러스(138540) 상위 5대" in out
    assert out.index("현대차</strong>") < out.index("138540") < out.index("기아</strong>")


def test_aum_named_for_each_etf():
    """12-25 1727: 비교 글의 순자산 칸이 첫 ETF 것만 나왔다."""
    src = open(os.path.join(ROOT, "ondo/etf/data.py"), encoding="utf-8").read()
    fn = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "_build_advanced_sections")
    env = {}
    exec(compile(ast.Module([fn], []), "data", "exec"), env)
    out = env["_build_advanced_sections"]({"0098F0.KS": {"name": "KODEX 원자력SMR", "aum_str": "약 1억 원"}, "SPY": {"aum_str": "약 2억 달러"}})
    assert "KODEX 원자력SMR(0098F0): <strong>약 1억 원" in out and "SPY: <strong>약 2억 달러" in out
