"""12-23 첫 화면 '직접 재는 숫자'(B안): 숫자가 자료와 같고, 낡거나 없으면 숫자만 빠지고 이름·링크는 남는지."""
import os
import re
import sys
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from site_pages import home_data as hd

DAY = date(2026, 12, 23)
ITEMS = [{"t": "KRW=X", "value": "1,337.3", "pos": 11, "as_of": "2026-12-23"}, {"t": "^TNX", "value": 5.011, "pos": 78, "as_of": "2026-12-22"},
         {"t": "GC=F", "value": "3,621.0", "pos": 6, "as_of": "2026-12-22"}]


def heat(day="2026-12-22"):
    return {"data": {"world": [{"t": "^KS11", "temp": 16.2, "date": day}, {"t": "^GSPC", "temp": 25.0, "date": day}],
                     "detail": {"^KS11": {"days": [["2026-06-22", 90.0, 9114.55], [day, 16.2, 5218.89]]},
                                "^GSPC": {"days": [["2026-12-01", 90.0, 8000.0], [day, 25.0, 7349.16]]}}}}


def test_numbers(monkeypatch):
    t8 = {"now": {"kospi": {"high": 9114.55, "high_date": "2026-06-22"}, "spx": {"high": 7818.93, "high_date": "2026-10-06"}}}
    real = hd._load
    monkeypatch.setattr(hd, "_load", lambda n: t8 if n == "t8_timeline.json" else real(n))
    h = hd.render(ITEMS, DAY, heat())
    assert 'class="t0"><span>코스피</span><b>16°</b>꽁꽁' in h and 'class="t1"><span>S&amp;P 500</span><b>25°</b>쌀쌀' in h
    assert "1,337.3원" in h and "5.011%" in h and "3,621달러" in h and "$3,621" in h and "left:78%" in h
    assert "−42.7%" in h and "06-22 고점 대비" in h
    assert "−8.1%" in h and "12-01 고점 대비" in h      # 연표(주 1회) 뒤에 새 고점이 나오면 그 고점으로
    assert 'data-asof="2026-12-23"' in h and "12-22 종가" in h
    ko, en = h.split('<section class="o-sec hd o-en"')
    assert all(f'href="{hd.U}/en/' in m for m in re.findall(r'<a[^>]*href="[^"]*"', en))      # 영어엔 한국어 전용 페이지 링크 없음


def test_stale_or_missing_hides_numbers_only():
    for h in (hd.render(None, DAY, {}), hd.render([dict(x, as_of="2026-12-10") for x in ITEMS], DAY, heat("2026-12-10"))):
        assert "hd-chips" not in h and "hd-bars" not in h and "hd-dd" not in h and " 종가" not in h and "아침" not in h
        assert h.count("is-nonum") == 4 and "시장 체온계" in h and "ONDO Board" in h


def test_date_label():
    from datetime import datetime
    a, b = datetime(2026, 12, 23, 14, 0), datetime(2026, 12, 23, 15, 45)
    assert hd._when([("코스피", "2026-12-22"), ("S&P 500", "2026-12-22")], a) == "12-22 종가"
    mix = [("코스피", "2026-12-23"), ("S&P 500", "2026-12-22")]
    assert hd._when(mix, a) == "코스피 12-23 장중 · S&amp;P 500 12-22 종가" and hd._when(mix, b).startswith("코스피 12-23 종가")


def test_links_every_data_page():
    from site_pages import data_hub as dh
    h = hd.render(None, DAY, {})
    for slug in [x[0] for x in dh.DAILY + dh.TABLES]:
        assert f"{hd.U}/{slug}/" in h, slug
    assert f"자료 {len(dh.DAILY) + len(dh.TABLES)}개 모두 보기" in h


def test_template_slot_and_nav_order():
    c = open(os.path.join(ROOT, "theme/templates/front-page.html"), encoding="utf-8").read()
    assert c.index("o-intro") < c.index("{{HOME_DATA}}") < c.index('id="o-latest"') < c.index('class="o-cats"')
    nav = open(os.path.join(ROOT, "theme/parts/header.html"), encoding="utf-8").read()
    assert re.search(r'<nav[^>]*>\s*<a class="o-ko" href="https://ondo99.com/data/">데이터</a>', nav)


def test_refresh_updates_or_creates(monkeypatch):
    class R:
        def __init__(self, j): self.status_code, self._j, self.text = 200, j, ""
        def json(self): return self._j
        def raise_for_status(self): pass

    class S:
        def __init__(self, have): self.have, self.posts = have, []
        def get(self, *a, **k): return R([{"id": 77, "slug": hd.SLUG}] if self.have else [])
        def post(self, url, **k): self.posts.append((url, k["json"])); return R({"id": 77})
    monkeypatch.setattr(hd, "_api", lambda: ({}, "https://x/blocks"))
    a, b = S(True), S(False)
    assert hd.refresh(ITEMS, a) == 0 and a.posts[0][0] == "https://x/blocks/77" and "slug" not in a.posts[0][1]
    assert hd.refresh(ITEMS, b) == 0 and b.posts[0][0] == "https://x/blocks" and b.posts[0][1]["slug"] == hd.SLUG
    monkeypatch.setattr(hd, "find", lambda: 77)
    assert hd.slot() == '<!-- wp:block {"ref":77} /-->'
    monkeypatch.setattr(hd, "find", lambda: None)
    assert "직접 재는 숫자" in hd.slot()
