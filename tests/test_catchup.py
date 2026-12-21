"""12-22 깃허브가 건너뛴 주간 예약을 10분 점검이 대신 부르는지."""
from datetime import datetime, timezone

from site_pages import catchup


def t(s):
    return datetime.fromisoformat(s).replace(tzinfo=timezone.utc)


def test_due_window_and_once():
    no = lambda job, since: False
    assert catchup.to_run(t("2026-12-21T20:20"), {}, no) == []                       # 40분 전
    got = catchup.to_run(t("2026-12-21T23:41"), {}, no)
    assert [k for k, _ in got] == ["weekly-sync"] and got[0][1] == t("2026-12-21T20:00")
    assert catchup.to_run(t("2026-12-21T23:41"), {"weekly-sync": "2026-12-21T20:00:00+00:00"}, no) == []
    assert catchup.to_run(t("2026-12-22T17:00"), {}, no) == []                       # 20시간 넘음
    assert catchup.to_run(t("2026-12-21T23:41"), {}, lambda j, s: True) == []        # 예약이 돌았음
    assert [k for k, _ in catchup.to_run(t("2026-12-20T22:00"), {}, no)] == ["health-report"]
