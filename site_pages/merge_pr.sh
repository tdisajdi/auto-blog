#!/bin/bash
# 지부 PR 합치기(12-02): 머리 커밋을 맞춰(검토 순서 ①) 받아 main과 합치고(기록 파일은 .gitattributes union), 시험 통과면 ship.sh로 합침.
# GitHub 합치기 API는 union을 안 써서 기록 파일이 자주 충돌(하루 3번) → 이 스크립트로. 사용: site_pages/merge_pr.sh PR번호 머리커밋
set -u
cd "$(git rev-parse --show-toplevel)" || exit 1
n=$1; want=$2
read -r ref sha < <(gh api repos/tdisajdi/auto-blog/pulls/$n --jq '"\(.head.ref) \(.head.sha)"')
[[ "$sha" == "$want"* ]] || { echo "❌ 머리 커밋이 다름: $sha (기대 $want)"; exit 1; }
[ -n "$(git status --porcelain)" ] && { echo "❌ 커밋 안 한 변경이 있음"; exit 1; }
git fetch -q origin main "$ref" && git checkout -q -B "claude/merge-pr-$n" origin/main || exit 1
git config merge.json3.driver "python site_pages/json_merge.py %O %A %B"   # 12-08: JSON 기록 충돌 자동 합침
git merge -q --no-edit FETCH_HEAD -m "지부 PR #$n 합침" || { echo "❌ 합치기 충돌(기록 파일 밖) - 직접 확인"; git diff --name-only --diff-filter=U; exit 1; }
site_pages/ship.sh "지부 PR #$n 합침" "지부 PR #$n ($ref @ ${sha:0:7})를 main과 합쳐 올림(기록 파일 union)"
