"""규칙 노트 탭 자동 띄우기(12-01 T10): 사용자 말의 주제에 맞는 규칙 칸 원문을 짧게 띄운다.
디자인 칸은 design_rules.py가 맡는다. 목차는 lab/roles/INDEX.md - 사본을 두지 않고 원본 칸에서 그때그때 뽑는다.
너무 많이 띄우면 소음이라 주제마다 칸 하나(또는 줄 몇 개)만."""
import json
import os
import re
import sys

ROOT = os.environ.get("CLAUDE_PROJECT_DIR", ".")
# (말 속 낱말, 파일, 칸 머리 앞부분, 그 칸에서 이 낱말이 든 줄만 - 없으면 칸 전체)
TOPICS = [
    (r"기업 ?글|기업 소개|회사 글", "lab/roles/posting/BRIEF.md", "C. 기업 소개 글 규칙", None),
    (r"번역|영어판|영문판|영어 글", "lab/roles/english/BRIEF.md", "4. 번역 관행", None),
    (r"공개 ?(일정|속도|시간)|예약|하루 ?몇 ?편|발행 ?(시간|간격)", "CLAUDE.md", "일하는 방식", r"공개 속도|상록 글"),
    (r"고침 ?초안|부분 고침|패치|patch", "lab/roles/posting/BRIEF.md", "W. 부분 고침 원칙", None),
    (r"지부|하위 ?세션|PR ?검토|합치기", "CLAUDE.md", "지부", None),
    (r"애드센스|심사", "CLAUDE.md", "목표", None),
]
MAX = 40


def section(rel, head, only):
    try:
        lines = open(os.path.join(ROOT, rel), encoding="utf-8").read().split("\n")
    except OSError:
        return []
    for i, l in enumerate(lines):
        m = re.match(r"^(#+) (.+)", l)
        if m and m.group(2).startswith(head):
            lvl = len(m.group(1))
            out = [l]
            for x in lines[i + 1:]:
                n = re.match(r"^(#+) ", x)
                if n and len(n.group(1)) <= lvl:
                    break
                if x.strip() and (not only or re.search(only, x)):
                    out.append(x)
            return out
    return []


def main():
    try:
        prompt = json.load(sys.stdin).get("prompt", "")
    except Exception:
        return
    if "task-notification" in prompt or prompt.lstrip().startswith("<system"):
        return
    out = []
    for pat, rel, head, only in TOPICS:
        if re.search(pat, prompt, re.I):
            sec = section(rel, head, only)
            if sec:
                out.append(f"[규칙 노트 자동 알림 - {rel} § {head}]")
                out += sec
    if out:
        print("\n".join(out[:MAX]))
        if len(out) > MAX:
            print(f"… (나머지는 원문에서 - 목차 lab/roles/INDEX.md)")


main()
