"""12-17 자동 운영: 추천 자료 점검·운영 감시의 판정 칸."""
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site_pages"))
import data_gate  # noqa: E402
import ops_watch  # noqa: E402

IVV_OLD = """===== 자료만 보기: ETF 비교 =====
- 기간별 수익률(2026년 12월 16일 기준): 1개월 -4.96%, 1년 +nan%
- 운용보수(연): 0.03%
[같은 기간 비교 - 코드 계산, 두 ETF 모두 자료가 있는 2021-12-17~2026-12-16(약 5.0년)]
- 기초지수가 다름: IVV는 'Large Blend', 360750는 'S&P 500'"""


def test_gate_catches_ivv_errors():
    got = data_gate.issues_in(IVV_OLD, ["IVV", "360750.KS"])
    assert any("nan" in g for g in got) and any("기초지수" in g for g in got) and any("원화" in g for g in got), got


def test_gate_passes_clean_and_flags_missing():
    ok = IVV_OLD.replace("+nan%", "+12.0%").replace("- 기초지수가 다름: IVV는 'Large Blend', 360750는 'S&P 500'", "").replace(
        "5.0년)]", "5.0년) 해외 상장(IVV)은 달러 가격에 그날 원/달러 환율을 곱해 원화로 바꾼 값]")
    assert data_gate.issues_in(ok, ["IVV", "360750.KS"]) == []
    assert data_gate.issues_in("오류만", ["IVV"])[0].startswith("자료 뽑기 실패")


def test_watch_rules():
    now = dt.datetime(2026, 12, 17, 10, 0, tzinfo=dt.timezone.utc)
    sch = [{"id": 1, "kind": "ko", "at": "2026-12-17T01:00:00Z"}, {"id": 2, "kind": "ko", "at": "2026-12-17T09:00:00Z"},
           {"id": 3, "kind": "en", "at": "2026-12-16T01:00:00Z", "failed": "x", "result": "영어판 실패"},
           {"id": 4, "kind": "ko", "at": "2026-12-16T01:00:00Z", "done": "y"}]
    got = ops_watch.schedule_issues(sch, now)
    assert len(got) == 2 and any("밀림: 1 " in g for g in got) and any("실패: 3" in g for g in got), got
    rec = {"ticker": "IVV", "created_at": "2026-12-17T03:00:00", "data_check": {"ok": False, "issues": ["nan"]}}
    assert len(ops_watch.rec_issues(rec, now)) == 2
    assert ops_watch.rec_issues(dict(rec, taken="x"), now) == []
    tue = dict(rec, created_at="2026-12-21T22:34:00", data_check={"ok": True})     # 한국 화요일 아침 추천 - 새 글 없는 날
    assert ops_watch.rec_issues(tue, dt.datetime(2026, 12, 22, 5, 0, tzinfo=dt.timezone.utc)) == []
    wed = dict(tue, created_at="2026-12-22T22:34:00")
    assert len(ops_watch.rec_issues(wed, dt.datetime(2026, 12, 23, 5, 0, tzinfo=dt.timezone.utc))) == 1
    prs = [{"number": 9, "head": {"ref": "claude/posting-x"}, "created_at": "2026-12-17T05:00:00Z"},
           {"number": 8, "head": {"ref": "claude/fix"}, "created_at": "2026-12-17T01:00:00Z"}]
    assert ops_watch.pr_issues(prs, now) == ["지부 PR #9 3시간 넘게 열림(claude/posting-x)"]
    runs = {"workflow_runs": [{"conclusion": "failure", "name": "a", "id": 1, "created_at": "2026-12-17T08:00:00Z"},
                              {"conclusion": "failure", "name": "b", "id": 2, "created_at": "2026-12-16T08:00:00Z"},
                              {"conclusion": "success", "name": "c", "id": 3, "created_at": "2026-12-17T09:00:00Z"}]}
    assert len(ops_watch.run_issues(runs, now)) == 1
    ops_watch._OPEN = {"claude/open"}
    red = {"conclusion": "failure", "name": "t", "head_branch": "claude/merged", "event": "push", "id": 8, "created_at": "2026-12-17T08:00:00Z"}
    green = {"conclusion": "success", "name": "t", "head_branch": "claude/next", "event": "push", "id": 9, "created_at": "2026-12-17T09:00:00Z"}
    assert len(ops_watch.run_issues({"workflow_runs": [red]}, now)) == 1      # 시험 실패인 채 합친 것은 알림(L33)
    assert ops_watch.run_issues({"workflow_runs": [red, green]}, now) == []   # 뒤에 같은 시험이 성공하면 지움
    runs = {"workflow_runs": [
        {"conclusion": "failure", "name": "t", "head_branch": "main", "event": "push", "id": 4, "created_at": "2026-12-17T08:00:00Z"},
        {"conclusion": "success", "name": "t", "head_branch": "main", "event": "push", "id": 5, "created_at": "2026-12-17T09:00:00Z"},
        {"conclusion": "failure", "name": "t", "head_branch": "claude/merged", "event": "pull_request", "id": 6, "created_at": "2026-12-17T08:00:00Z"},
        {"conclusion": "failure", "name": "t", "head_branch": "claude/open", "event": "pull_request", "id": 7, "created_at": "2026-12-17T08:00:00Z"}]}
    got = ops_watch.run_issues(runs, now)
    assert len(got) == 1 and "#7" in got[0], got   # 다시 성공한 main·합친 브랜치의 옛 실패는 뺌
