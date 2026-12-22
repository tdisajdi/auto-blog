"""토큰 없는 운영 감시(12-17 자동 운영 - 사용자 '규칙 중 깃허브에 맡길 수 있는 건 맡기자').

  python site_pages/ops_watch.py      깃허브 실행·예약표·열린 PR·아침 추천을 한 번에 보고 lab/ops_status.json에 적음
왜: 회장 세션의 5시간 안전망이 같은 확인을 사람처럼 했는데 12-16~17 네 번 모두 '할 일 0'(토큰만 씀).
    기계적 확인은 여기서 하고, 새 문제가 생길 때만 텔레그램. 회장 안전망은 이 파일만 읽고 문제가 있을 때만 일한다.
깃허브 실행 안에서는 GITHUB_TOKEN·GITHUB_REPOSITORY로 읽음(없으면 그 칸은 건너뜀).
"""
import datetime as dt
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "lab", "ops_status.json")
PR_STALE_H = 3          # 지부 PR이 이만큼 합쳐지지 않으면 놓친 보고로 봄
NEW_POST_DAYS = (2, 4, 6)   # 12-22: 새 글은 수·금·일(한국 요일, 월=0) - 다른 날 추천은 안 맡기는 것이 정상
REC_STALE_H = 4         # 아침 추천을 이만큼 지부에 안 맡기면 알림
RUN_LOOKBACK_H = 6


def _t(s):
    return dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))


def _gh(path):
    import requests
    tok, repo = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN"), os.environ.get("GITHUB_REPOSITORY")
    if not tok or not repo:
        return None
    r = requests.get(f"https://api.github.com/repos/{repo}/{path}", timeout=30,
                     headers={"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"})
    return r.json() if r.ok else None


def schedule_issues(items, now):
    out = []
    for it in items:
        if it.get("done"):
            continue
        if it.get("failed"):
            out.append(f"예약 실패: {it['id']} {it.get('kind')} - {it.get('result', '')[:60]}")
        elif it.get("at") and now - _t(it["at"]) > dt.timedelta(hours=8):
            out.append(f"예약이 8시간 넘게 밀림: {it['id']} {it.get('kind')} (예정 {it['at']})")
    return out


def rec_issues(p, now):
    if not p or p.get("taken") or p.get("hold"):      # 12-17: 사용자가 텔레그램 '보류'
        return []
    out = []
    dc = p.get("data_check") or {}
    if dc and not dc.get("ok"):
        out.append("아침 추천 자료 문제: " + "; ".join(dc.get("issues") or [])[:200])
    try:
        made = dt.datetime.fromisoformat(p["created_at"])
        made = made if made.tzinfo else made.replace(tzinfo=dt.timezone.utc)   # 기록은 깃허브(UTC) 시각
        if (made + dt.timedelta(hours=9)).weekday() in NEW_POST_DAYS and now - made > dt.timedelta(hours=REC_STALE_H):
            out.append(f"아침 추천을 {REC_STALE_H}시간 넘게 지부에 안 맡김: {p.get('label') or p.get('ticker')}")
    except (KeyError, ValueError):
        pass
    return out


def pr_issues(prs, now):
    out = []
    for pr in prs or []:
        ref = (pr.get("head") or {}).get("ref", "")
        if ref.startswith(("claude/posting-", "claude/english-", "claude/design-")) and now - _t(pr["created_at"]) > dt.timedelta(hours=PR_STALE_H):
            out.append(f"지부 PR #{pr['number']} {PR_STALE_H}시간 넘게 열림({ref})")
    return out


_OPEN = None


def _open_heads():
    """열린 PR의 머리 브랜치(못 읽으면 빈 집합 - 그러면 claude/ PR 시험 실패는 건너뜀: 합친 브랜치가 대부분)."""
    global _OPEN
    if _OPEN is None:
        prs = _gh("pulls?state=open&per_page=50") or []
        _OPEN = {p.get("head", {}).get("ref") for p in prs if isinstance(p, dict)}
    return _OPEN


def run_issues(runs, now):
    out, seen, passed = [], set(), set()
    # 12-17: 같은 실행 종류·브랜치는 가장 최근 것만(이미 고쳐 다시 성공했거나 합쳐 끝난 브랜치의 옛 실패를 6시간 내내 알리지 않게)
    for r in sorted((runs or {}).get("workflow_runs", []), key=lambda r: r.get("created_at", ""), reverse=True):
        # 12-22: 합쳐 끝난 claude/ 브랜치의 push 실패는 '뒤에 같은 시험이 성공'했을 때만 지움(main은 시험을 안 돌리므로 그 전엔 진짜 신호)
        if r.get("conclusion") == "success":
            passed.add(r.get("name"))
        elif (r.get("event") == "push" and str(r.get("head_branch", "")).startswith("claude/")
              and r.get("name") in passed and r.get("head_branch") not in _open_heads()):
            continue
        k = (r.get("name"), r.get("head_branch"), r.get("event"))
        if k in seen:
            continue
        seen.add(k)
        if r.get("event") == "pull_request" and str(r.get("head_branch", "")).startswith("claude/") and r.get("head_branch") not in _open_heads():
            continue
        if r.get("conclusion") in ("failure", "cancelled", "timed_out") and now - _t(r["created_at"]) < dt.timedelta(hours=RUN_LOOKBACK_H):
            out.append(f"깃허브 실행 {r['conclusion']}: {r.get('name', '')[:30]} #{r['id']} ({r['created_at']})")
    return out


def main():
    now = dt.datetime.now(dt.timezone.utc)
    issues = []
    try:
        sch = json.load(open(os.path.join(ROOT, "lab", "publish_schedule.json"), encoding="utf-8")).get("items", [])
        issues += schedule_issues(sch, now)
    except Exception as e:
        issues.append(f"예약표 읽기 실패: {type(e).__name__}")
    try:
        p = json.load(open(os.path.join(ROOT, "pending_recommendation.json"), encoding="utf-8"))
    except Exception:
        p = None
    issues += rec_issues(p, now)
    issues += pr_issues(_gh("pulls?state=open&per_page=50"), now)
    issues += run_issues(_gh("actions/runs?per_page=50"), now)
    old = {}
    if os.path.exists(OUT):
        try:
            old = json.load(open(OUT, encoding="utf-8"))
        except Exception:
            old = {}
    digest = hashlib.sha1("\n".join(sorted(issues)).encode()).hexdigest()[:12]
    out = {"checked": now.strftime("%Y-%m-%dT%H:%MZ"), "ok": not issues, "issues": issues, "digest": digest}
    stale = not old.get("checked") or now - _t(old["checked"]) > dt.timedelta(hours=4)
    if digest != old.get("digest") or stale:     # 같은 상태면 4시간에 한 번만 적음(커밋 줄이기) - 회장은 checked 시각으로 신선도 판단
        json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"[운영 감시] {'이상 없음' if not issues else str(len(issues)) + '건'}")
    for i in issues:
        print("  -", i)
    if issues and digest != old.get("digest"):          # 새 문제일 때만 울림(같은 문제로 매시간 울리지 않게)
        try:
            import blog_engine as be
            be._telegram_send_message("🔎 운영 감시\n" + "\n".join("- " + i for i in issues))
        except Exception as e:
            print("알림 실패:", type(e).__name__)
    return 0


if __name__ == "__main__":
    sys.exit(main())
