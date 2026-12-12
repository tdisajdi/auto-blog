"""12-12 사용자 '연표는 어디서 들어가?' - 공개 페이지 4개(연표·체온계·비율표·세금 숫자)가 어디서도 링크되지 않았음(L 고아 페이지).
공개된 한국어 데이터 페이지는 머리글·바닥글·첫 화면 또는 데이터 모음(site_pages/data_hub.py, 머리글 '데이터' 탭)에서 링크돼야 한다."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP = {"about", "insights", "bio", "patents", "trend", "energy", "society", "etf"}   # 옛 허브·빈 페이지(분야 메뉴는 카테고리 주소로 링크)
NEW = ["market-heat-index", "market-events-timeline", "data"]   # 백업에 아직 없는 공개 페이지


def test_every_public_page_is_linked():
    links = "".join((ROOT / p).read_text(encoding="utf-8") for p in
                    ("theme/parts/header.html", "theme/parts/footer.html", "theme/templates/front-page.html", "site_pages/data_hub.py"))
    slugs = NEW[:]
    for f in (ROOT / "site_backup" / "pages").glob("*.json"):
        d = json.loads(f.read_text(encoding="utf-8"))
        url = d.get("URL") or ""
        if d.get("status") == "publish" and "/en/" not in url:
            slugs.append(url.rstrip("/").rsplit("/", 1)[-1])
    import re
    hub = set(re.findall(r'\("([a-z0-9-]+)", "', (ROOT / "site_pages/data_hub.py").read_text(encoding="utf-8")))
    orphan = [s for s in slugs if s not in SKIP and s not in hub and f"ondo99.com/{s}/" not in links]
    assert not orphan, f"어디서도 링크 안 된 공개 페이지: {orphan} - data_hub.py ITEMS(DAILY/TABLES)에 넣을 것"
