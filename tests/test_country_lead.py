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
    assert "루피/원 환율" in txt and "제목 질문의 답 - 도입" in txt
    cn = g.render_local(rows, g.COUNTRIES["china"])   # 12-04 884: 중국은 제목 답이 계산표
    assert "제목 질문의 답은 위 계산 예시 표" in cn and "도입 첫 문단에 이 숫자로" not in cn


def test_plan_lead_check():
    ns = _pick("ondo/writing/desk.py", "_must_plan", "_lead_missed")
    lead = {"q": "루피 약세가 원화 수익을 얼마나 깎았나", "words": ["루피"]}
    bad = {"sections": [{"heading": "국내 상장과 미국 상장, 무엇이 다를까", "goal": "구조 차이"}]}
    good = {"sections": [{"heading": "루피가 약해지자 원화 수익은", "goal": "-"}]}
    assert ns["_lead_missed"](bad, lead) and ns["_lead_missed"](good, lead) is None and ns["_lead_missed"](bad, None) is None
    txt = ns["_must_plan"]([lead["q"], "판단 기준"], lead)
    assert txt.startswith("[첫 섹션 질문") and txt.count(lead["q"]) == 1 and "판단 기준" in txt


def test_calc_local_uses_etf_table_starts():
    """12-02 846: 현지 지수 창은 ETF 표와 같은 시작일(행 수로 자르면 15~51일 어긋남)."""
    import guide_calcs as g
    d = pd.date_range("2020-01-01", periods=1700, freq="B")
    idx = pd.Series(range(1, 1701), index=d, dtype=float)
    ccy = pd.Series(10.0, index=d)
    start = d[-240].strftime("%Y-%m-%d")
    rows = g.calc_local(idx, ccy, {"1년": start})
    assert [r["label"] for r in rows] == ["1년"] and rows[0]["start"] == start
    txt = g.render_local(g.calc_local(idx, ccy), g.COUNTRIES["japan"])
    assert txt.count("\n- ") <= 3          # 가장 긴 기간 + 통화 영향 가장 큰 기간 + 주석


def test_plan_problem_bait_and_thin():
    ns = _pick("ondo/writing/desk.py", "_plan_problem")
    import re
    ns["re"] = re
    ns["_BAIT"] = re.compile(r"비밀|충격|진실|완벽|총정리|무조건|대박|모르면 손해")
    secs = [{"heading": "a", "chars": 1200}] * 3
    assert "낚시어" in ns["_plan_problem"]({"title": "환율의 비밀", "sections": secs})
    assert "분량" in ns["_plan_problem"]({"title": "t", "sections": [{"heading": "a", "chars": 800}] * 3})
    assert ns["_plan_problem"]({"title": "t", "sections": secs}) is None


def test_title_matches_lead():
    """12-02: 제목 질문과 첫 섹션 질문이 다르면 도입이 lead에만 답해 '제목 질문에 답함'이 빠짐(846 1차, 857 dry:에서 발견).
    lead가 있는 나라는 제목에 lead의 핵심 말(통화·지수 이름)이 하나는 있어야 한다."""
    import re
    import guide_calcs as g
    src = open(os.path.join(ROOT, "explainer_engine.py"), encoding="utf-8").read()
    for k, c in g.COUNTRIES.items():
        if not c.get("lead"):
            continue
        m = re.search(r'"id": "market-%s", "title": "([^"]+)"' % k, src)
        assert m, k
        assert any(w in m.group(1) for w in c["lead"]["words"]), (k, m.group(1))


def test_hist_expr_cross(monkeypatch):
    """12-02 884: 하루치만 주는 Yahoo 티커 대신 두 종가를 곱하거나 나눠 만든다."""
    import guide_calcs as g
    d = pd.date_range("2024-01-01", periods=5, freq="B")
    data = {"ASHR": [30.0, 31, 32, 33, 34], "CNY=X": [7.0, 7, 7.1, 7.2, 7.2], "KRW=X": [1400.0, 1410, 1420, 1430, 1440]}
    monkeypatch.setattr(g, "_hist", lambda t, period="5y", interval="1d", adjust=True: pd.DataFrame({"Close": data[t]}, index=d + pd.Timedelta(hours=5 if t == "ASHR" else 0)))
    a = g._hist_expr("ASHR*CNY=X")
    assert abs(a["Close"].iloc[0] - 210.0) < 1e-9 and len(a) == 5
    c = g._hist_expr("KRW=X/CNY=X")
    assert abs(c["Close"].iloc[-1] - 200.0) < 1e-9
    assert g.COUNTRIES["china"]["ccy"] == "KRW=X/CNY=X" and "000300.SS" not in g.COUNTRIES["china"]["local"]


def test_calc_years():
    import guide_calcs as g
    d = pd.bdate_range("2021-01-04", "2024-03-29")
    u = pd.Series([100 * (1.0004 ** i) for i in range(len(d))], index=d)
    f = pd.Series(1300.0, index=d)
    k = pd.Series([1000 * (1.0002 ** i) for i in range(len(d))], index=d)[d >= "2022-06-01"]
    rows = g.calc_years(u, f, k)
    assert [r[0] for r in rows] == [2022, 2023]           # 2021은 전년 자료 없음, 2024는 덜 찬 해
    assert rows[0][2] is None and rows[1][2] is not None   # 국내 ETF는 2022 중간 상장 → 2022 비움
    txt = g.render_years(rows, {"usd_name": "INDA(iShares)", "kr_name": "TIGER 인도"})
    assert "가장 좋았던 해: 202" in txt and "가장 크게 갈린 해: 2023년" in txt
    assert txt.count("년:") == 0       # 12-08: 해마다 줄을 다 주지 않음(나열 방지)


def test_why_drift():
    """12-02 832 2차: 씨앗에 없는 '왜'를 기획 제목·첫 섹션에 넣으면 다시 받음."""
    import re
    ns = _pick("ondo/writing/desk.py", "_why_drift")
    ns["_WHY"] = re.compile(r"왜(?!곡)")
    seed = "엔비디아, 매출이 연평균 +100.0% 늘 때 주가는 얼마나 따라왔나"
    plan = {"title": "엔비디아 성장 속 최근 주가는 왜 다를까", "sections": [{"heading": "a"}]}
    assert ns["_why_drift"](plan, seed)
    assert ns["_why_drift"]({"title": "t", "sections": [{"heading": "주가는 왜 -12.7%일까"}]}, seed)
    assert ns["_why_drift"]({"title": "주가 왜곡 없이 보기", "sections": [{"heading": "a"}]}, seed) is None
    assert ns["_why_drift"](plan, "왜 엔화는 약할까") is None


def test_intro_answered_plan_note():
    """12-08 884: 도입이 표 숫자로 답하는 나라 글은 첫 섹션에 '계산표 다시 늘어놓지 말 것'."""
    import guide_calcs as g
    ns = _pick("ondo/writing/desk.py", "_must_plan")
    assert "다시 늘어놓지" in ns["_must_plan"]([], g.COUNTRIES["china"]["lead"])
    assert "다시 늘어놓지" not in ns["_must_plan"]([], g.COUNTRIES["japan"]["lead"])
