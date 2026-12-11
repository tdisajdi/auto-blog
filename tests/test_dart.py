"""12-08 DART 공시 대조(ondo/dart.py) - 네트워크 없이 응답 해석·대조만."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ondo import dart


def _it(div, nm, a, b, c):
    return {"bsns_year": "2025", "fs_div": div, "sj_div": "IS", "account_nm": nm,
            "thstrm_amount": a, "frmtrm_amount": b, "bfefrmtrm_amount": c}


def test_parse_prefers_consolidated():
    items = [_it("OFS", "매출액", "1", "1", "1"),
             _it("CFS", "매출액", "300,870,903,000,000", "258,935,494,000,000", "302,231,360,000,000"),
             _it("CFS", "영업이익", "32,725,961,000,000", "6,566,976,000,000", "43,376,630,000,000"),
             _it("CFS", "당기순이익(손실)", "34,451,351,000,000", "15,487,100,000,000", "55,654,077,000,000")]
    vals, basis = dart.parse_accounts(items)
    assert basis == "CFS"
    assert vals[2025]["rev"] == 300870903000000 and vals[2023]["op"] == 43376630000000
    assert vals[2024]["net"] == 15487100000000


def test_reconcile_replaces_and_reports():
    fin = [(2023, 100.0, 10.0, 8.0), (2024, 200.0, 20.0, 15.0), (2025, 300.0, 30.0, 25.0)]
    d = {2024: {"rev": 210.0, "op": 20.0, "net": 15.0}, 2025: {"rev": 300.0, "op": 30.0, "net": 25.0}}
    new, diffs, ok, no_rev = dart.reconcile(fin, d)
    assert new[1] == (2024, 210.0, 20.0, 15.0) and new[0] == fin[0]
    assert ok == [2024, 2025] and diffs == [(2024, "매출", 200.0, 210.0)] and no_rev == []


def test_financial_company_keeps_yahoo_revenue():
    fin = [(2025, 21.0, None, 5.8)]
    new, diffs, ok, no_rev = dart.reconcile(fin, {2025: {"op": 7.5, "net": 5.9}})
    assert new == [(2025, 21.0, None, 5.9)] and no_rev == [2025] and diffs == []


def test_check_without_key_keeps_yahoo(monkeypatch):
    monkeypatch.delenv("DART_API_KEY", raising=False)
    fin = [(2025, 1.0, 1.0, 1.0)]
    assert dart.check("005930.KS", fin) == (fin, "", [])
    assert dart.check("AAPL", fin) == (fin, "", [])


def test_restated_older_report_not_mixed(monkeypatch):
    # 최신(2025) 보고서는 2023을 2.9로 다시 씀, 2023 보고서는 2023을 3.7로 → 2022는 붙이지 않음
    reps = {2025: ("2.9", "3.1", "3.3"), 2023: ("3.7", "3.0", "2.5")}

    class R:
        def __init__(self, y): self.y = y
        def json(self):
            a = reps.get(self.y)
            if not a:
                return {"status": "013"}
            cur, prev, pp = (a[2], a[1], a[0]) if self.y == 2025 else (a[0], a[1], a[2])
            return {"status": "000", "list": [_it("CFS", "매출액", cur, prev, pp) | {"bsns_year": str(self.y)}]}
    monkeypatch.setattr(dart, "corp_code", lambda c: "1")
    monkeypatch.setattr(dart, "_get", lambda path, p, timeout=20: R(int(p["bsns_year"])))
    got, basis, restated = dart.annual("207940", [2022, 2023, 2024, 2025])
    assert restated and sorted(got) == [2023, 2024, 2025] and got[2023]["rev"] == 2.9


def test_sec_parse_annual_latest_filed():
    from ondo import sec
    facts = {"facts": {"us-gaap": {
        "Revenues": {"units": {"USD": [
            {"start": "2024-09-29", "end": "2025-09-27", "val": 416, "form": "10-K", "filed": "2025-10-31"},
            {"start": "2025-06-29", "end": "2025-09-27", "val": 102, "form": "10-K", "filed": "2025-10-31"},   # 분기 - 뺌
            {"start": "2023-10-01", "end": "2024-09-28", "val": 390, "form": "10-K", "filed": "2024-11-01"},
            {"start": "2023-10-01", "end": "2024-09-28", "val": 391, "form": "10-K", "filed": "2025-10-31"}]}},   # 재작성 - 늦은 것
        "NetIncomeLoss": {"units": {"USD": [
            {"start": "2024-09-29", "end": "2025-09-27", "val": 112, "form": "10-Q", "filed": "2025-08-01"}]}}}}}
    out = sec.parse_facts(facts)
    assert out == {2025: {"rev": 416.0}, 2024: {"rev": 391.0}}


def test_sec_without_contact_keeps_yahoo(monkeypatch):
    from ondo import sec
    monkeypatch.delenv("SEC_CONTACT_EMAIL", raising=False)
    fin = [(2025, 1.0, 1.0, 1.0)]
    assert sec.check("AAPL", fin) == (fin, "", []) and sec.check("005930.KS", fin) == (fin, "", [])


def test_sec_quarter_q4_from_annual_minus_9m():
    from ondo import sec
    U = lambda st, en, v, form="10-Q", filed="2025-01-01": {"start": st, "end": en, "val": v, "form": form, "filed": filed}
    facts = {"facts": {"us-gaap": {"Revenues": {"units": {"USD": [
        U("2025-07-01", "2025-09-30", 30), U("2025-01-01", "2025-09-30", 80),
        U("2025-01-01", "2025-12-31", 110, "10-K", "2026-02-01")]}}}}}
    q = sec.parse_quarter_facts(facts)
    assert q["2025-09-30"]["rev"] == 30 and q["2025-12-31"]["rev"] == 30


def test_sec_ifrs_picks_matching_currency():
    from ondo import sec
    R = lambda v: [{"start": "2025-01-01", "end": "2025-12-31", "val": v, "form": "20-F", "filed": "2026-04-01"}]
    facts = {"facts": {"ifrs-full": {"Revenue": {"units": {"USD": R(120), "TWD": R(3800)}},
                                      "ProfitLossFromOperatingActivities": {"units": {"TWD": R(1700)}}}}}
    out = sec.parse_facts(facts, ref=3700)
    assert out.pop("_unit") == "TWD" and out == {2025: {"rev": 3800.0, "op": 1700.0}}


def test_stale_record_after_rewrite(tmp_path, monkeypatch):
    """12-08 870: 다시 쓰기 뒤 실행 기록이 없으면 옛 기록을 쓰지 않음."""
    from site_pages import publish_passed as pp
    (tmp_path / "lab" / "patches").mkdir(parents=True)
    (tmp_path / "lab" / "patches" / "9.before-rewrite-202612080218.json").write_text("[]")
    monkeypatch.setattr(pp, "ROOT", str(tmp_path))
    assert pp.stale_after_rewrite(9, {"started_at": "2026-11-22T03:00:00"})
    assert not pp.stale_after_rewrite(9, {"started_at": "2026-12-08T03:00:00"})
    assert not pp.stale_after_rewrite(8, {"started_at": "2026-11-22T03:00:00"})


def test_company_lead_answer_line():
    """12-08 881: 기업 글 lead에 도입 첫 문단용 답(낙폭 + 연간 매출 변화)."""
    from ondo.company import company_lead
    _t, lead = company_lead("MSFT", fin=[(2022, 100, 30, 20), (2025, 142.4, 40, 30)],
                            dd={"now_vs_peak": -28.5, "high_date": "2025-07-28"}, own={"margin": 28.1})
    assert "-28.5%" in lead["answer"] and "+42.4%" in lead["answer"]


def test_company_judge_line():
    import pandas as pd
    from ondo.company import judge_line
    s = judge_line([(2025, 100, 30, 20)], [(pd.Timestamp("2026-09-30"), 50, 20, )])
    assert "10.0%p 높음" in s and "판단 기준" in s
    assert judge_line([(2025, 100, None, 20)], [(pd.Timestamp("2026-09-30"), 50, 20)]) == ""


def test_blocks_only_fact_and_policy():
    from ondo.writing.desk import blocks
    assert blocks({"severity": "치명", "by": "독자 편집", "problem": "x"})
    assert blocks({"severity": "중요", "by": "사실 검증", "problem": "자료에 없는 원인"})
    assert blocks({"severity": "중요", "by": "정책·신뢰", "problem": "권유"})
    assert not blocks({"severity": "중요", "by": "독자 편집", "problem": "중복"})
    assert not blocks({"severity": "중요", "by": "사실 검증", "problem": "[누락] 질문: ..."})
    assert not blocks({"severity": "사소", "by": "사실 검증", "problem": "x"})


def test_recent_rewrite_cap(tmp_path):
    import datetime, json, topic_engine
    d = tmp_path / "logs" / "2026-12"; d.mkdir(parents=True)
    today = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S")
    (d / "a.json").write_text(json.dumps({"topic_id": "VOO", "started_at": today,
                                          "result": {"reason": "다시 쓴 판이 기준 미달 - 원래 글 유지"}}), encoding="utf-8")
    (d / "b.json").write_text(json.dumps({"topic_id": "fx", "started_at": today, "result": {"status": "passed_draft"}}),
                              encoding="utf-8")
    assert topic_engine._recent_rewrite("VOO", root=str(tmp_path)) == today[:10]
    assert topic_engine._recent_rewrite("fx", root=str(tmp_path)) is None
    old = (datetime.datetime.utcnow() - datetime.timedelta(days=20)).strftime("%Y-%m-%dT00:00:00")
    (d / "c.json").write_text(json.dumps({"topic_id": "GOOGL", "started_at": old,
                                          "steps": [{"step": "최고 판 임시글"}]}), encoding="utf-8")
    assert topic_engine._recent_rewrite("GOOGL", root=str(tmp_path)) is None


def test_link_account_page():
    from ondo.checks import lint
    h = "<h3>계좌</h3><p>해외 상장 ETF는 ISA·연금저축으로 직접 살 수 없습니다. 다음 문장입니다.</p><p>ISA 또 나옵니다.</p>"
    fx = []
    out = lint.link_account_page(h, fx)
    assert out.count("tax-account-numbers") == 1 and "살 수 없습니다(계좌별 한도와 날짜: <a" in out and fx
    assert lint.link_account_page(out) == out                     # 두 번 붙지 않음
    assert lint.link_account_page("<p>The ISA rule applies.</p>") == "<p>The ISA rule applies.</p>"
    assert lint.link_account_page("<p>계좌 이야기 없음입니다.</p>") == "<p>계좌 이야기 없음입니다.</p>"


def test_twin_title_no_tax():
    # 12-09 쌍둥이 비교 제목이 '세금'을 약속하던 과장(1247·1303) 재발 방지
    src = open("etf_auto.py", encoding="utf-8").read()
    i = src.index('must_key == "comparison_twin"')
    seed = src[i:src.index("\n", i)]
    assert "세금" not in seed


def test_publish_route_same_gate_as_desk():
    # 12-10 884: 공개 두 번째 길이 옛 기준(중요 전부)으로 [누락]만 남은 글을 막음
    from site_pages.publish_passed import blocking
    assert not blocking("[중요·사실 검증] → [누락] 질문: 판단 기준이 빠짐")
    assert not blocking("[중요·독자 편집] '문장' → 반복")
    assert blocking("[중요·사실 검증] '숫자' → 자료와 다름")
    assert blocking("[치명·정책] 단정")
    assert not blocking("[사소·독자 편집] 반복")


def test_zero_mdd_not_missing():
    # 12-10 1316: 진짜 0.00% MDD를 '데이터 없음'으로 보이던 모순
    import ast
    src = open("ondo/etf/visuals.py", encoding="utf-8").read()
    fn = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "_mdd_value")
    ns = {}
    exec(ast.get_source_segment(src, fn), ns)   # 무거운 import(.env) 없이 함수만
    _mdd_value = ns["_mdd_value"]
    assert "_ZERO_MDD if mdd_ok" in src
    assert _mdd_value({"mdd": "0.00%"}) == (0.0, True)
    assert _mdd_value({}) == (0.0, False)
    assert _mdd_value({"mdd": "N/A"})[1] is False
    assert _mdd_value({"mdd": "-12.3%"})[0] < 0


def test_code_josa_and_nested_gloss():
    # 12-10 1316 '479080가', 12-11 1325 '0.1%p(%p(퍼센트포인트): …)'
    from ondo.checks.lint import fix_and_check
    h, _, fixes = fix_and_check("<p>479080가 높았고 481050와 459580는 비슷했으며 102105이 낮았습니다. 0.1%p(%p(퍼센트포인트): 비율 차이)</p>")
    assert "479080이 " in h and "481050과 " in h and "459580은 " in h and "102105가 " in h
    assert "%p(퍼센트포인트: 비율 차이)" in h
    assert "2026년" not in h


def test_parking_class_line_and_issue_news_rule():
    """12-10 1316 파킹형 성격 지어냄 → 분류 줄(자료에 없음 포함), 12-11 1325 기사 링크를 계산 숫자에 붙임 → 뉴스 머리말 규칙."""
    from ondo.writing import analysis as a

    class E:
        _is_overseas_listed = staticmethod(lambda d: False)
    park = str(a.ticker_facts("459580.KS", {"name": "KODEX CD금리액티브(합성)", "index": "KAP CD 91일"}, E(), "12-11"))
    assert "초단기 금리 연동(파킹형)" in park and "이 자료에 없음" in park
    assert "파킹형" not in str(a.ticker_facts("360750.KS", {"name": "TIGER 미국S&P500", "index": "S&P 500"}, E(), "12-11"))
    src = open(os.path.join(os.path.dirname(__file__), "..", "explainer_engine.py"), encoding="utf-8").read()
    assert "코드 계산 숫자)에는 기사 이름·링크를 붙이지 않음" in src
