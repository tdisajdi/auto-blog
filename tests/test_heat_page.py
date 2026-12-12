"""12-12 시장 체온계 페이지: 시안 자료로 그려 보고 워드프레스에서 깨질 것·빠진 것을 잡는다."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "site_pages"))

from ondo import heat_page as hp

MOCK = ROOT / "lab" / "mock" / "heat"


def _page():
    d = json.loads((MOCK / "heat.json").read_text(encoding="utf-8"))
    return d, hp.render(d, chk=(MOCK / "check.txt").read_text(encoding="utf-8"))


def test_wordpress_safe_and_no_double_title():
    import upload
    d, h = _page()
    assert upload._amp_in_script(h) == []        # 스크립트 속 &는 워드프레스가 깨뜨림
    assert "<h1" not in h                         # 제목은 테마가 h1으로 찍음
    assert "신호는 아닙니다" in h and "hx-stale" in h
    assert "공포탐욕지수" in h and "볼린저밴드" in h


def test_not_uploaded_when_data_short():
    d, _ = _page()
    assert hp.usable(d)
    few = {"world": d["world"][:5], "detail": d["detail"]}
    assert not hp.usable(few)
    no_kospi = {"world": d["world"], "detail": {k: v for k, v in d["detail"].items() if k != "^KS11"}}
    assert not hp.usable(no_kospi)


def test_particle():
    _, h = _page()
    assert "한국 증시 전체)는" in h and "500곳)은" in h
