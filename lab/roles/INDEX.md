# 규칙 노트 목차 (부서별 탭)

11-26 사용자: "말로만 하지 말고 파일로, 부서별로 정리하면 오류가 적다."
- 이 파일은 **목차만** 둔다. 규칙 원문은 옮겨 적지 않고 `파일 § 칸 머리` 위치만 적는다(두 곳에 쓰면 어긋남).
- 각 세션은 **자기 탭**과 '모두' 탭만 읽는다. 일 맡기는 글에는 글번호·주제·주소만(규칙은 파일로).
- 규칙 파일에 칸이 생기거나 이름이 바뀌면 그날 여기를 고친다. `tests/test_rule_index.py`가
  ①여기 적힌 칸이 실제로 있는지 ②규칙 파일의 모든 칸이 여기 어딘가에 있는지 검사한다(빠지면 시험이 깨짐).
- 자동 띄우기: 말 속 낱말(기업 글·번역·공개 일정·표지 등)에 맞는 칸을 `.claude/hooks/rule_tabs.py`가 띄운다
  (디자인 칸은 `.claude/hooks/design_rules.py`).

## 0. 모두 (모든 세션이 처음에)
- CLAUDE.md § 목표
- CLAUDE.md § 말하기·기록
- CLAUDE.md § 지킬 것
- lab/DECISIONS.txt
- PROJECT_STATUS.txt

## 1. 회장 (운영 세션)
- CLAUDE.md § 일하는 방식
- CLAUDE.md § 지부
- CLAUDE.md § 결정할 때
- CLAUDE.md § 배우고 넓히기
- lab/BACKLOG.txt

### 1-a. 디자인 (디자인 지부 lab/roles/design/ - 12-01 T11)
- lab/roles/design/BRIEF.md § 0. 시작할 때
- lab/roles/design/BRIEF.md § 1. 할 일과 안 할 일
- lab/roles/design/BRIEF.md § 2. 도구
- lab/roles/design/BRIEF.md § 3. 작업 순서
- lab/roles/design/BRIEF.md § 4. 점검표
- lab/roles/design/BRIEF.md § 5. 오류를 찾았을 때
- lab/roles/design/LESSONS.txt
- design/DESIGN_NOTES.txt § [순서
- design/DESIGN_NOTES.txt § [콘셉트
- design/DESIGN_NOTES.txt § [색·글꼴]
- design/DESIGN_NOTES.txt § [목차
- design/DESIGN_NOTES.txt § [글 화면
- design/DESIGN_NOTES.txt § [옆 칸
- design/DESIGN_NOTES.txt § [글 끝]
- design/DESIGN_NOTES.txt § [표·그래프
- design/DESIGN_NOTES.txt § [표지
- design/DESIGN_NOTES.txt § [캐릭터
- design/DESIGN_NOTES.txt § [SNS 카드
- design/DESIGN_NOTES.txt § [사이트 구조
- design/DESIGN_NOTES.txt § [기술 주의]
- theme/DESIGN.md

### 1-b. 공개 일정·속도·표지
- CLAUDE.md § 일하는 방식
- lab/publish_schedule.json
- ondo/media/art_auto.py

## 2. 한글 지부 (lab/roles/posting/)
- lab/roles/posting/BRIEF.md § 0. 시작할 때
- lab/roles/posting/BRIEF.md § 1. 할 일과 안 할 일
- lab/roles/posting/BRIEF.md § 2. 도구
- lab/roles/posting/BRIEF.md § 3. 작업 순서
- lab/roles/posting/BRIEF.md § 3-b. 상록 글 보강
- lab/roles/posting/BRIEF.md § 4. 점검표 A
- lab/roles/posting/BRIEF.md § 5. 점검표 B
- lab/roles/posting/BRIEF.md § 6. 오류를 찾았을 때
- lab/roles/posting/BRIEF.md § 7. 원문 규칙
- lab/roles/posting/BRIEF.md § R. 공통 작가 규칙
- lab/roles/posting/BRIEF.md § G. 기획 관점
- lab/roles/posting/BRIEF.md § W. 글 설계 규칙
- lab/roles/posting/BRIEF.md § W. 부분 고침 원칙
- lab/roles/posting/BRIEF.md § W. 고쳐쓰기 원칙
- lab/roles/posting/BRIEF.md § D. 운영 기록에서 온
- lab/roles/posting/BRIEF.md § V. 검토 기준 원문 (review_common
- lab/roles/posting/BRIEF.md § V. 검토 기준 원문 (review_fact
- lab/roles/posting/BRIEF.md § V. 검토 기준 원문 (review_reader
- lab/roles/posting/BRIEF.md § V. 검토 기준 원문 (review_policy
- lab/roles/posting/BRIEF.md § V. 검토 기준 원문 (review_value
- lab/roles/posting/LESSONS.txt
- lab/roles/posting/IMPROVE.txt
- ondo/writing/prompts/rules.txt

### 2-a. 글 종류별 (그 종류에만 걸리는 규칙)
- 기업 글: lab/roles/posting/BRIEF.md § C. 기업 소개 글 규칙
- ETF 설명 글·기업 글 공통: lab/roles/posting/BRIEF.md § C. ETF 설명 글·기업 글 공통
- ETF 분석·비교 글: lab/roles/posting/BRIEF.md § C. ETF 분석·비교 글
- 다른 분야(에너지·사회 - 지금은 ETF만 공개): lab/roles/posting/BRIEF.md § C. 다른 분야 규칙

## 3. 영어 지부 (lab/roles/english/)
- lab/roles/english/BRIEF.md § 0. 시작할 때
- lab/roles/english/BRIEF.md § 1. 할 일과 안 할 일
- lab/roles/english/BRIEF.md § 2. 도구
- lab/roles/english/BRIEF.md § 3. 작업 순서
- lab/roles/english/BRIEF.md § 4. 번역 관행
- lab/roles/english/BRIEF.md § 5. 점검표
- lab/roles/english/BRIEF.md § 6. 오류를 찾았을 때
- lab/roles/english/BRIEF.md § 7. 원문 규칙
- lab/roles/english/BRIEF.md § R. 번역 도구와 대조 규칙
- lab/roles/english/BRIEF.md § D. 영어판에 닿는 결정
