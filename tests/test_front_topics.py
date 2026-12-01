"""12-01 T4 B안: 글 없는 분야 카드는 첫 화면에서 지우고, 하나 남으면 한 줄 + 인기 태그."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def test_hide_empty_cards_and_tags():
    from site_pages import theme_push as tp
    c = open(os.path.join(ROOT, "theme/templates/front-page.html"), encoding="utf-8").read()
    out = tp.hide_empty(c, slugs=["energy", "society", "energy-commodities", "population-society"],
                        tags=[("ko", "QQQ", "https://ondo99.com/tag/qqq/")])
    assert "/category/energy/" not in out and "/category/society/" not in out and "COMING SOON" not in out.split("o-boardban")[0]
    assert "1 TOPIC<" in out and "o-cats-one" in out and 'href="https://ondo99.com/tag/qqq/">#QQQ' in out
    full = tp.hide_empty(c, slugs=[], tags=[])
    assert "3 TOPICS" in full and "o-cats-one" not in full and "o-cat-tags" not in full
