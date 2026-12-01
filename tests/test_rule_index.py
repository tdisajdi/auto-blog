"""12-01 T10 규칙 노트 목차(lab/roles/INDEX.md): ①목차가 가리키는 파일·칸이 실제로 있는지 ②규칙 파일의 모든 칸이 목차에 있는지."""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(ROOT, "lab", "roles", "INDEX.md")
# 칸까지 빠짐 검사를 하는 규칙 파일 → 칸 머리 찾는 법
RULE_FILES = {"CLAUDE.md": r"^## (.+)", "design/DESIGN_NOTES.txt": r"^(\[.+)",
              "lab/roles/posting/BRIEF.md": r"^###? (.+)", "lab/roles/english/BRIEF.md": r"^###? (.+)",
              "lab/roles/design/BRIEF.md": r"^###? (.+)"}


def heads(rel):
    pat = RULE_FILES[rel]
    return [m.group(1).strip() for l in open(os.path.join(ROOT, rel), encoding="utf-8") if (m := re.match(pat, l))]


def refs():
    out = []
    for l in open(INDEX, encoding="utf-8"):
        m = re.match(r"^- (?:[^:]+: )?([\w./-]+\.(?:md|txt|json|py))(?: § (.+))?\s*$", l.rstrip())
        if m:
            out.append((m.group(1), (m.group(2) or "").strip()))
    return out


def test_index_refs_exist():
    rs = refs()
    assert len(rs) > 30
    for f, h in rs:
        assert os.path.exists(os.path.join(ROOT, f)), f"목차의 파일 없음: {f}"
        if h:
            hit = [x for x in heads(f) if x.startswith(h)]
            assert len(hit) == 1, f"목차 칸 '{f} § {h}'이 {len(hit)}개 칸과 맞음(정확히 1개여야)"


def test_every_rule_section_indexed():
    rs = refs()
    for f in RULE_FILES:
        mine = [h for g, h in rs if g == f and h]
        for x in heads(f):
            assert any(x.startswith(h) for h in mine), f"규칙 칸이 목차에 없음: {f} § {x} → lab/roles/INDEX.md에 넣기"
