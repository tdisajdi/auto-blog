"""12-02 1136: 제목 고침은 본문에 있는 숫자(상품 이름 TOP2·1Q 등)를 새 숫자로 막지 않는다."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from site_pages.patch_post import apply


def test_title_number_in_body_ok():
    body = "<p>1Q K반도체TOP2+ 와 3개 상품</p>"
    t, probs = apply("옛 제목", [{"field": "title", "old": "옛 제목", "new": "반도체 ETF 3종: 1Q K반도체TOP2+"}], body)
    assert not probs and "3종" in t


def test_title_new_number_blocked():
    t, probs = apply("옛 제목", [{"field": "title", "old": "옛 제목", "new": "수익 57%"}], "<p>본문</p>")
    assert probs
