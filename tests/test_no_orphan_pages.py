"""12-12 사용자 '연표는 어디서 들어가?' - 공개 페이지 4개(연표·체온계·비율표·세금 숫자)가 어디서도 링크되지 않았음(L 고아 페이지).
공개된 한국어 데이터 페이지는 머리글·바닥글·첫 화면 중 한 곳에서 링크돼야 한다(독자·구글 모두 찾을 길)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP = {"about", "insights", "bio", "patents", "trend", "energy", "society", "etf"}   # 옛 허브·빈 페이지(분야 메뉴는 카테고리 주소로 링크)
NEW = ["market-heat-index", "market-events-timeline"]   # 백업에 아직 없는 공개 페이지


def test_every_public_page_is_linked():
    links = "".join((ROOT / p).read_text(encoding="utf-8") for p in
                    ("theme/parts/header.html", "theme/parts/footer.html", "theme/templates/front-page.html"))
    slugs = NEW[:]
    for f in (ROOT / "site_backup" / "pages").glob("*.json"):
        d = json.loads(f.read_text(encoding="utf-8"))
        url = d.get("URL") or ""
        if d.get("status") == "publish" and "/en/" not in url:
            slugs.append(url.rstrip("/").rsplit("/", 1)[-1])
    orphan = [s for s in slugs if s not in SKIP and f"ondo99.com/{s}/" not in links]
    assert not orphan, f"어디서도 링크 안 된 공개 페이지: {orphan} - 바닥글 READ 칸 등에 넣을 것"
