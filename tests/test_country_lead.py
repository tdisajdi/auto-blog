"""12-02: 나라 글 3편이 같은 뼈대 → 나라마다 다른 첫 섹션 질문(lead)과 그 자료(현지 지수·통화)."""
import ast, os, sys
import pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def _pick(path, *names):
    src = open(os.path.join(ROOT, path), encoding="utf-8").read()
    nodes = [n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name in names]
    ns = {}
    exec(compile(ast.Module(nodes, []), path, "exec"), ns)
    return ns


def test_leads_differ_by_country():
    import guide_calcs as g
    leads = [g.COUNTRIES[k]["lead"] for k in ("japan", "india", "china")]
    assert len({l["q"] for l in leads}) == 3 and all(l["words"] for l in leads)


def test_calc_local_combines_index_and_currency():
    import guide_calcs as g
    d = pd.date_range("2021-01-04", periods=1400, freq="B")
    idx = pd.Series([100 * (1.0003 ** i) for i in range(1400)], index=d)
    ccy = pd.Series([10 * (0.9999 ** i) for i in range(1400)], index=d + pd.Timedelta(hours=9))   # 시각이 달라도 날짜로 맞춤
    rows = g.calc_local(idx, ccy)
    assert [r["label"] for r in rows] == ["1년", "3년", "5년"]
    r = rows[0]
    assert abs(r["krw"] - ((1 + r["index"] / 100) * (1 + r["ccy"] / 100) - 1) * 100) < 1e-9 and r["index"] > 0 > r["ccy"]
    txt = g.render_local(rows, g.COUNTRIES["india"])
    assert "루피/원 환율" in txt and "첫 섹션 질문" in txt


def test_plan_lead_check():
    ns = _pick("ondo/writing/desk.py", "_must_plan", "_lead_missed")
    lead = {"q": "루피 약세가 원화 수익을 얼마나 깎았나", "words": ["루피"]}
    bad = {"sections": [{"heading": "국내 상장과 미국 상장, 무엇이 다를까", "goal": "구조 차이"}]}
    good = {"sections": [{"heading": "루피가 약해지자 원화 수익은", "goal": "-"}]}
    assert ns["_lead_missed"](bad, lead) and ns["_lead_missed"](good, lead) is None and ns["_lead_missed"](bad, None) is None
    txt = ns["_must_plan"]([lead["q"], "판단 기준"], lead)
    assert txt.startswith("[첫 섹션 질문") and txt.count(lead["q"]) == 1 and "판단 기준" in txt
