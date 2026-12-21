"""12-22 깃허브가 주간 예약(월 20:00 UTC 성적표·서치콘솔·비율표, 일 21:00 UTC 상태 점검)을 건너뜀 - 10분 점검이 대신 부른다.
예약 시각 40분 뒤~20시간 안에, 그 뒤로 그 잡이 실제로 돈 실행이 없으면 workflow_dispatch(site_pages=<키>)로 한 번 넣는다.
한 예약에 한 번만(lab/catchup.json에 예약 시각 기록)."""
import json
import os
import sys
from datetime import datetime, timedelta, timezone

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.path.join(ROOT, "lab", "catchup.json")
JOBS = {"weekly-sync": ("sync-performance", 0, 20), "health-report": ("health-report", 6, 21)}   # 키: (잡 이름, UTC 요일 월=0, UTC 시)


def last_due(now, wd, hr):
    d = (now - timedelta(days=(now.weekday() - wd) % 7)).replace(hour=hr, minute=0, second=0, microsecond=0)
    return d if d <= now else d - timedelta(days=7)


def to_run(now, state, ran):
    """부를 키 목록. ran(잡 이름, 시작) → 그 시각 뒤로 그 잡이 돌았나."""
    out = []
    for key, (job, wd, hr) in JOBS.items():
        due = last_due(now, wd, hr)
        if not (timedelta(minutes=40) <= now - due <= timedelta(hours=20)) or state.get(key) == due.isoformat():
            continue
        if not ran(job, due):
            out.append((key, due))
    return out


def main():
    tok, repo = os.environ.get("GITHUB_TOKEN"), os.environ.get("GITHUB_REPOSITORY", "tdisajdi/auto-blog")
    if not tok:
        print("catchup: 토큰 없음 - 건너뜀")
        return 0
    h = {"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"}
    api = f"https://api.github.com/repos/{repo}"
    state = json.load(open(STATE, encoding="utf-8")) if os.path.exists(STATE) else {}

    def ran(job, since):
        r = requests.get(f"{api}/actions/workflows/publish.yml/runs", headers=h, timeout=30,
                         params={"created": ">=" + since.strftime("%Y-%m-%dT%H:%M:%SZ"), "per_page": 100}).json()
        for run in r.get("workflow_runs", []):
            if run.get("event") not in ("schedule", "workflow_dispatch"):
                continue
            jobs = requests.get(run["jobs_url"], headers=h, timeout=30).json().get("jobs", [])
            if any(j["name"] == job and j.get("conclusion") != "skipped" for j in jobs):
                return True
        return False

    now = datetime.now(timezone.utc)
    for key, due in to_run(now, state, ran):
        r = requests.post(f"{api}/actions/workflows/publish.yml/dispatches", headers=h, timeout=30,
                          json={"ref": "main", "inputs": {"site_pages": key}})
        print(f"catchup: {key} 예약({due:%m-%d %H:%M}Z)이 안 돌아 대신 넣음 → {r.status_code}")
        if r.status_code == 204:
            state[key] = due.isoformat()
            json.dump(state, open(STATE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
