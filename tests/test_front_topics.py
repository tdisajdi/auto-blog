"""12-01 T4 B안: 글 없는 분야 카드는 첫 화면에서 지우고, 하나 남으면 한 줄 + 인기 태그."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def test_hide_empty_cards_and_tags():
    from site_pages import theme_push as tp
    c = open(os.path.join(ROOT, "theme/templates/front-page.html"), encoding="utf-8").read()
    out = tp.hide_empty(c, slugs=["energy", "society", "energy-commodities", "population-society"],
                        tags=[("ko", "QQQ", "https://ondo99.com/tag/qqq/")])
    assert "/category/energy/" not in out and "/category/society/" not in out and out.count("COMING SOON") == 1   # 최근 글이 없을 때 문구 하나뿐
    assert "1 TOPIC<" in out and "o-cats-one" in out and 'href="https://ondo99.com/tag/qqq/">#QQQ' in out
    full = tp.hide_empty(c, slugs=[], tags=[])
    assert "3 TOPICS" in full and "o-cats-one" not in full and "o-cat-tags" not in full


def test_card_crop_matches_cover_layout():
    """12-01 T14: 첫 화면 카드는 표지의 그림 칸만 잘라 보임 - 표지 틀 숫자가 바뀌면 CSS도 같이 바꿔야 함."""
    import os
    import re
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    src = open(os.path.join(root, "ondo", "media", "cover.py"), encoding="utf-8").read()
    css = open(os.path.join(root, "theme", "ondo.css"), encoding="utf-8").read()
    W, H = map(int, re.search(r"^W, H = (\d+), (\d+)", src, re.M).groups())
    P = int(re.search(r"^\s+P = (\d+)", src, re.M).group(1))
    right, top = map(int, re.search(r"px_, py_ = W - P - (\d+), (\d+)", src).groups())
    x0 = W - P - right
    want = {"width": W / P * 100, "height": W / P * H / W / 0.75 * 100,
            "left": -x0 / P * 100, "top": -(top / P + 0.125) / 0.75 * 100}
    rule = re.search(r"\.o-list \.wp-block-post-featured-image img \{([^}]*)\}\n/\* T14", css).group(1)
    for k, v in want.items():
        got = float(re.search(r"(?<![-\w])" + k + r": (-?[\d.]+)%", rule).group(1))
        assert abs(got - v) < 0.05, (k, got, v)


def test_hero_postcard_crop_matches_cover_layout():
    """12-01 버그(디자인 지부 발견): 대문 엽서가 표지 아래 출처 글줄까지 잘랐음 → 그림 칸만. 표지 틀이 바뀌면 같이."""
    import os
    import re
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    src = open(os.path.join(root, "ondo", "media", "cover.py"), encoding="utf-8").read()
    css = open(os.path.join(root, "theme", "ondo.css"), encoding="utf-8").read()
    W, H = map(int, re.search(r"^W, H = (\d+), (\d+)", src, re.M).groups())
    P = int(re.search(r"^\s+P = (\d+)", src, re.M).group(1))
    right, top = map(int, re.search(r"px_, py_ = W - P - (\d+), (\d+)", src).groups())
    x0 = W - P - right
    m = re.search(r"\.o-hero-cards \.pc i \{[^}]*background-size: ([\d.]+)% auto; background-position: ([\d.]+)% ([\d.]+)%", css)
    size, px, py = map(float, m.groups())
    assert abs(size - W / P * 100) < 0.05
    assert abs(px - (x0 / P) / (W / P - 1) * 100) < 0.2
    assert abs(py - (top / P) / (H / P - 1) * 100) < 0.2


def test_about_postcard_crop_and_pick():
    """12-01 T6: 소개 페이지 엽서도 표지의 그림 칸만(정사각) + 나라마다 '그 나라 그림이 든 가장 최근 글' 하나."""
    import os
    import re
    import sys
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sys.path.insert(0, root)
    src = open(os.path.join(root, "ondo", "media", "cover.py"), encoding="utf-8").read()
    css = open(os.path.join(root, "theme", "ondo.css"), encoding="utf-8").read()
    W, H = map(int, re.search(r"^W, H = (\d+), (\d+)", src, re.M).groups())
    P = int(re.search(r"^\s+P = (\d+)", src, re.M).group(1))
    right, top = map(int, re.search(r"px_, py_ = W - P - (\d+), (\d+)", src).groups())
    m = re.search(r"\.o-pcard i img \{[^}]*width: ([\d.]+)%[^}]*height: ([\d.]+)%[^}]*left: (-[\d.]+)%; top: (-[\d.]+)%", css)
    w, h, l, t = map(float, m.groups())
    assert abs(w - W / P * 100) < 0.05 and abs(h - H / P * 100) < 0.05
    assert abs(l + (W - P - right) / P * 100) < 0.05 and abs(t + top / P * 100) < 0.05
    from site_pages import postcards
    posts = [{"title": "알파벳은 어떤 회사인가", "URL": "u1", "featured_image": "i1"},
             {"title": "삼성전자는 어떤 회사인가", "URL": "u2", "featured_image": "i2"},      # 한국 글 + 한국 그림
             {"title": "애플은 어떤 회사인가", "URL": "u3", "featured_image": "i3"},          # 미국 두 번째 - 안 씀
             {"title": "닛케이 ETF", "URL": "u4", "featured_image": "i4"}]                  # 일본 글인데 미국 그림 빌림 - 안 씀
    assigned = {"알파벳은 어떤 회사인가": "usa/a.jpg", "삼성전자는 어떤 회사인가": "korea/b.jpg",
                "애플은 어떤 회사인가": "usa/c.jpg", "닛케이 ETF": "usa/d.jpg"}
    got = postcards.pick(posts, assigned)
    assert [(c, p["URL"]) for c, p in got] == [("korea", "u2"), ("usa", "u1")]
    page = '<div class="o-about-lead"></div>\n<div class="o-postcards" id="o-postcards"></div>\n<p>x</p>'
    out = postcards.fill(page, got)
    assert "지금까지 2개 나라" in out and 'href="u2"' in out and "NEXT ?" in out and out.endswith("<p>x</p>")
