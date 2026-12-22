#!/usr/bin/env python3
"""main 합치기는 site_pages/ship.sh(지부 PR은 merge_pr.sh)로만(L33 재발 2, 12-22): 시험 결과를 안 보고 API로 바로 합쳐
시험 실패인 채 #1079~1081이 들어감. ship.sh가 있는데 안 쓴 것이라 직접 합치는 명령을 막는다."""
import json
import re
import sys

DIRECT = re.compile(r"\bgh\s+pr\s+merge\b|\bgh\s+api\b[^\n;|&]*/pulls/[^\s/]+/(?:merge\b|ccr/auto_merge\b)")


def blocked(cmd):
    """직접 합치는 명령이면 True. 합쳤는지 조회(GET)만 하는 것은 통과."""
    m = DIRECT.search(cmd or "")
    return bool(m) and ("gh pr" in m.group(0) or bool(re.search(r"(?:-X|--method)[ =]?(?:PUT|POST)", cmd)))


def main():
    try:
        cmd = json.load(sys.stdin).get("tool_input", {}).get("command", "")
    except Exception:
        return 0
    if blocked(cmd):
        print("L33: main 합치기는 site_pages/ship.sh \"제목\" \"본문\"(지부 PR은 site_pages/merge_pr.sh 번호 커밋)로만 - 시험 통과를 확인하고 합칩니다.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
