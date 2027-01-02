#!/bin/bash
# 깃허브 수동 실행 하나를 넣고 끝날 때까지 기다린다(12-29: 임시 폴더에 두었다가 컴퓨터가 바뀌며 사라져 저장소로 옮김)
# 쓰기: site_pages/gow.sh <site_pages 값>        예) site_pages/gow.sh patch:826
#       REF=브랜치 로 다른 브랜치에서 실행
# 1-02: 실행 이름('수동 <값>')으로 찾음 - 처음 가장 먼저 만든 것을 집어 정기 실행을 제 것으로 잘못 봄(fact-recheck:852)
# 첫 줄 = "실행번호 잡번호 상태 결과", 그 뒤 = 작업 로그(워크플로 명령 줄 뺌)
R=repos/tdisajdi/auto-blog; REF=${REF:-main}; ROUTE=$1
[ -z "$ROUTE" ] && { echo "site_pages 값을 주세요" >&2; exit 2; }
# 12-07에 멈춘 채 'queued'로 남은 유령 실행이 있어 최근 6시간 것만 센다
busy() { local c; c=$(date -u -d '-6 hours' +%Y-%m-%dT%H:%M:%SZ); for s in queued in_progress pending waiting; do gh api "$R/actions/workflows/publish.yml/runs?status=$s&created=>=$c&per_page=5" --jq '.total_count'; done | paste -sd+ | bc; }
# 대기 자리는 하나뿐이라 다른 실행이 있으면 새로 넣지 않고 기다림(대기 중인 실행이 취소됨, 12-03)
for i in $(seq 1 160); do [ "$(busy)" = "0" ] && break; [ "$i" = 160 ] && { echo "40분 기다려도 앞 실행이 안 끝남" >&2; exit 3; }; sleep 15; done
T=$(date -u -d '-5 seconds' +%Y-%m-%dT%H:%M:%SZ)
gh api -X POST "$R/actions/workflows/publish.yml/dispatches" -f ref="$REF" -f "inputs[site_pages]=$ROUTE" >/dev/null || exit 4
ID=
for i in $(seq 1 20); do sleep 4; ID=$(gh api "$R/actions/workflows/publish.yml/runs?event=workflow_dispatch&branch=$REF&created=>=$T&per_page=5" --jq '.workflow_runs[]|[.id,.display_title]|@tsv' | awk -F'\t' -v t="수동 $ROUTE" '$2==t{print $1; exit}'); [ -n "$ID" ] && break; done
[ -z "$ID" ] && { echo "실행을 못 찾음" >&2; exit 5; }
for i in $(seq 1 240); do ST=$(gh api "$R/actions/runs/$ID" --jq '.status'); [ "$ST" = completed ] && break; sleep 10; done
J=$(gh api "$R/actions/runs/$ID/jobs" --jq '[.jobs[]|select(.conclusion!="skipped")][0]|[.id,.status,.conclusion]|@tsv')
echo "$ID $J"
gh api "$R/actions/jobs/$(echo "$J" | cut -f1)/logs" 2>/dev/null | cut -c30- | grep -v '36;1m'
