"""말한 것 vs 한 것 대조 재료(12-02 사용자 '어제 말한 것 중 안 한 것 다 확인해' - 손으로 대조하니 4건이 빠져 있었음).
이 세션 대화 기록(jsonl)에서 최근 N시간의 사용자 말과, 그 뒤 회장 답의 약속 줄(하겠습니다·내일·넘김·예약 등)만 뽑는다.
아침 계획에서 돌리고, 줄마다 BACKLOG·CHANGELOG·실행 기록에 있는지 회장이 대조한다(이 도구는 뽑기만 함).
사용: python site_pages/promise_audit.py [시간=24] [jsonl 경로(생략하면 가장 최근 세션 기록)]"""
import glob
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone

PROMISE = re.compile(r"하겠습니다|할게|내일|넘김|넘기|나중|다음 점검|예약하|확인하겠|적겠|맡기겠|드리겠|따져 보겠")
SKIP = ("SYSTEM NOTIFICATION", "built-in GitHub", "Stop hook", "worker process", "continued from", "<")


def _text(content):
    if isinstance(content, str):
        return content
    return " ".join(x.get("text", "") for x in content if isinstance(x, dict) and x.get("type") == "text")


def audit(path, hours=24):
    since = (datetime.now(timezone.utc) - timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M")
    out, cur, promises = [], None, []
    for line in open(path, encoding="utf-8"):
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get("timestamp", "") < since:
            continue
        if d.get("type") == "user":
            t = _text(d["message"].get("content")).strip()
            if t and not t.startswith("[") and not any(s in t[:200] for s in SKIP):
                if cur:
                    out.append((cur, promises))
                cur, promises = f"{d['timestamp'][5:16]} 사용자: {t[:200]}", []
        elif d.get("type") == "assistant" and cur:
            for c in d["message"].get("content", []):
                if c.get("type") == "text":
                    promises = [l.strip()[:220] for l in c["text"].splitlines() if PROMISE.search(l)] or promises
    if cur:
        out.append((cur, promises))
    return out


def main():
    hours = int(sys.argv[1]) if len(sys.argv) > 1 else 24
    path = sys.argv[2] if len(sys.argv) > 2 else max(glob.glob(os.path.expanduser("~/.claude/projects/*/*.jsonl")), key=os.path.getmtime)
    for u, ps in audit(path, hours):
        print("#", u.replace("\n", " "))
        for p in ps:
            print("   -", p)


if __name__ == "__main__":
    main()
