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
        if it.get("kind") == "ko" and not it.get("done") and not it.get("failed"):
            ok, why = st.ko_window(st._t(it["at"]))
            if not ok:
                bad.append(f"{it['id']} {it['at']}: {why}")
    assert not bad, bad
