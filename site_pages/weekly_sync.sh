#!/bin/bash
# 12-08 주간 동기화(성과·서치콘솔 색인·비율표) - 월요일 예약 잡과 수동 실행 'weekly-sync'가 같이 씀
S="${GITHUB_STEP_SUMMARY:-/dev/null}"
python etf_auto.py --sync-performance || echo "❌ 성과 동기화 실패" >> "$S"
python site_pages/gsc.py || echo "❌ 서치콘솔 자동 실패" >> "$S"
python site_pages/ratio_table.py publish || echo "❌ 비율표 갱신 실패" >> "$S"
