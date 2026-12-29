#!/bin/bash
# 회장 main 합치기(12-02 L33 재발 → 장치): 시험이 통과해야만 push·PR·합치기. 사용: site_pages/ship.sh "PR 제목" "본문"
# 시험 실패·충돌 표시가 있으면 멈춤(명령을 && || 로 이어 붙이다 실패가 지나간 일 2번: 12-01 fx 표, 12-02 수동 실행 스크립트 길이)
set -u
cd "$(git rev-parse --show-toplevel)" || exit 1
B=$(git branch --show-current)
[ "$B" = "main" ] && { echo "❌ main에서 바로 하지 않음"; exit 1; }
[ -n "$(git diff --name-only --diff-filter=U)" ] && { echo "❌ 충돌 표시가 남음(L38)"; exit 1; }
[ -n "$(git status --porcelain)" ] && { echo "❌ 커밋 안 한 변경이 있음"; git status --short; exit 1; }
LOG=$(mktemp); LOG2=$(mktemp)   # 12-22: 시나리오 시험과 나머지를 동시에(둘 다 통과해야 합침)
python -c 'import yfinance, FinanceDataReader, pytest' 2>/dev/null || pip install -q -r requirements.txt pytest 2>/dev/null   # 12-29 새 컴퓨터엔 묶음이 없음
python -m pytest -q tests/test_scenarios.py > "$LOG" 2>&1 & P=$!
python -m pytest -q tests --ignore=tests/test_scenarios.py > "$LOG2" 2>&1; R2=$?
wait $P; R1=$?
if [ $R1 -ne 0 ] || [ $R2 -ne 0 ]; then echo "❌ 시험 실패 - 합치지 않음"; tail -25 "$LOG" "$LOG2"; exit 1; fi
tail -qn1 "$LOG" "$LOG2"
for i in 1 2 3 4; do git push -q -u origin "$B" && break; sleep $((i * 2)); done
FOOT=$'\n\n🤖 Generated with [Claude Code](https://claude.com/claude-code)\n\nhttps://claude.ai/code/session_01EZ4surRXJoqFNCJ5XjkjWG'
n=$(gh api repos/tdisajdi/auto-blog/pulls -X POST -f title="$1" -f head="$B" -f base=main -f body="${2:-$1}$FOOT" --jq .number) || exit 1
sleep 8
echo "PR #$n 합침: $(gh api repos/tdisajdi/auto-blog/pulls/$n/merge -X PUT -f merge_method=merge -f sha="$(git rev-parse HEAD)" --jq .merged)"
