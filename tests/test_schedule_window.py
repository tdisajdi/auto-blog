"""12-09 884: 한국어 예약을 코드가 피하는 시간(12~13Z·창 밖·정각/30분)에 잡아 공개가 밀린 일 - 예약표를 시험으로 막음."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site_pages"))
import schedule_tick as st  # noqa: E402


def test_pending_ko_times_inside_window():
    items = json.load(open(os.path.join(os.path.dirname(st.__file__), "..", "lab", "publish_schedule.json")))["items"]
    bad = []
    for it in items:
        if it.get("kind") == "ko" and it.get("at") and not it.get("done") and not it.get("failed"):
            ok, why = st.ko_window(st._t(it["at"]))
            if not ok:
                bad.append(f"{it['id']} {it['at']}: {why}")
    assert not bad, bad


def test_assign_slots_rules():
    """12-17 자동 운영: 시각 없는 항목에 코드가 규칙대로 시각을 붙임(5~8시간·창 안·정각/30분 피함·하루 2편·영어는 한국어 뒤)."""
    import datetime as dt
    import random
    now = dt.datetime(2026, 12, 17, 1, 5, tzinfo=dt.timezone.utc)
    for seed in range(40):
        items = [{"id": 1, "kind": "ko", "at": "2026-12-17T02:47:00Z"},
                 {"id": 2, "kind": "ko"}, {"id": 3, "kind": "ko"}, {"id": 2, "kind": "en"}]
        st.assign_slots(items, now, random.Random(seed))
        ko = sorted(st._t(i["at"]) for i in items if i["kind"] == "ko")
        for a, b in zip(ko, ko[1:]):
            assert dt.timedelta(hours=5) <= b - a, (seed, items)
        for t in ko[1:]:
            assert st.ko_window(t)[0], (seed, t)
        days = [t.date() for t in ko]
        assert max(days.count(d) for d in days) <= 2, (seed, items)
        en = st._t(items[3]["at"])
        assert en - st._t(items[1]["at"]) >= dt.timedelta(hours=3) and en.hour not in (12, 13) and en.minute not in (0, 1, 30, 31), (seed, items)
