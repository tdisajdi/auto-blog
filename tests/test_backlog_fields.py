"""새 BACKLOG 항목(T18부터)은 '받는 사람'과 '다른 방식'을 적어야 함(12-01 L36 - 안에서만 파고든 제안을 막음)."""
import re
from pathlib import Path


def test_new_items_have_outside_and_alternative():
    text = Path(__file__).resolve().parent.parent.joinpath("lab/BACKLOG.txt").read_text(encoding="utf-8")
    bad = []
    for line in text.splitlines():
        m = re.match(r"- \[[ ~x끝]*\] T(\d+) ", line)
        if m and int(m.group(1)) >= 18 and not ("받는 사람:" in line and "다른 방식:" in line):
            bad.append(line[:40])
    assert not bad, bad
