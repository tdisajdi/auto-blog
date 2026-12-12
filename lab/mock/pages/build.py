"""12-12 데이터 페이지 모양 시안: 실제 머리글·바닥글 + 사이트 CSS + 페이지 본문. python lab/mock/pages/build.py market_map"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent.parent
sys.path.insert(0, str(ROOT))
from site_pages import theme_push

name, title = sys.argv[1], sys.argv[2]
strip = lambda t: t.replace("<!-- wp:html -->", "").replace("<!-- /wp:html -->", "")
css = strip(theme_push.css_block())
head = strip((ROOT / "theme/parts/header.html").read_text(encoding="utf-8")).replace("{{THERMO_INK}}", theme_push.svg(True))
head = "\n".join(x for x in head.split("\n") if "category/energy/" not in x and "category/society/" not in x)
foot = strip((ROOT / "theme/parts/footer.html").read_text(encoding="utf-8")).replace("{{MASCOT_STRIP}}", "")
body = (ROOT / f"lab/{name}.html").read_text(encoding="utf-8")
(HERE / f"{name}.html").write_text(
    f'<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>{title}</title>{css}'
    f'<body class="o-lang-ko page"><div class="wp-site-blocks">{head}<div class="o-page-head"><div class="o-wrap"><h1 class="wp-block-post-title">{title}</h1></div></div>'
    f'<main class="o-page"><div class="wp-block-post-content">{body}</div></main>{foot}</div>', encoding="utf-8")
print("ok")
