"""12-12 자료원 건강 점검: 3번 연속 실패 → 바꾸기 알림, 2주 5번 → 사용자 알림만, 같은 알림 7일에 한 번."""
import json

from ondo.checks import source_health as sh


def test_judge_three_in_a_row():
    h = [["2026-12-10", False], ["2026-12-11", False], ["2026-12-12", False]]
    kinds, f = sh.judge(h, "2026-12-12", {})
    assert kinds == ["3연속"] and f == 3


def test_judge_scattered_five_in_two_weeks():
    h = [[f"2026-12-{d:02d}", d % 2 == 0] for d in range(1, 13)]     # 하루 걸러 실패 - 연속은 아님
    kinds, f = sh.judge(h, "2026-12-12", {})
    assert kinds == ["2주5번"] and f == 6


def test_judge_no_repeat_within_week():
    h = [["2026-12-10", False], ["2026-12-11", False], ["2026-12-12", False]]
    assert sh.judge(h, "2026-12-12", {"3연속": "2026-12-08"})[0] == []
    assert sh.judge(h, "2026-12-12", {"3연속": "2026-12-04"})[0] == ["3연속"]


def test_main_records_and_alerts(tmp_path):
    p = tmp_path / "s.json"
    p.write_text(json.dumps({"other": 1, "source_health": {"A": {"hist": [["2000-01-01", False], ["2000-01-02", False]], "alerted": {}}}}))
    sent = []
    probes = [("A", lambda: False), ("B", lambda: True), ("C", lambda: None), ("D", lambda: 1 / 0)]
    sh.main(probes, send=sent.append, state_path=str(p))
    st = json.loads(p.read_text())
    assert st["other"] == 1 and "C" not in st["source_health"]
    assert st["source_health"]["B"]["hist"][-1][1] is True and st["source_health"]["D"]["hist"][-1][1] is False
    assert sent and "A: 3번 연속" in sent[0]
    sh.main(probes, send=sent.append, state_path=str(p))           # 같은 날 다시: 덮어쓰기, 알림 반복 없음
    assert len(json.loads(p.read_text())["source_health"]["A"]["hist"]) == 3 and len(sent) == 1
