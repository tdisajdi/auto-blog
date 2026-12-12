"""12-12 데이터 탭 시안: 실제 머리글·바닥글(theme/parts) + 사이트 CSS + site_pages/data_hub.render(). python lab/mock/data/build.py"""
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "site_pages"))
import data_hub

from site_pages import theme_push

shutil.copy(ROOT / "lab/mock/heat/heat.json", ROOT / "lab/heat.json") if not (ROOT / "lab/heat.json").exists() else None
d = json.loads((ROOT / "lab/heat.json").read_text(encoding="utf-8"))
strip = lambda t: t.replace("<!-- wp:html -->", "").replace("<!-- /wp:html -->", "")
css = strip(theme_push.css_block())
head = strip((ROOT / "theme/parts/header.html").read_text(encoding="utf-8")).replace("{{THERMO_INK}}", theme_push.svg(True))
head = "\n".join(x for x in head.split("\n") if "category/energy/" not in x and "category/society/" not in x)   # 글 3편 안 된 분야는 숨김(실제와 같게)
foot = strip((ROOT / "theme/parts/footer.html").read_text(encoding="utf-8")).replace("{{MASCOT_STRIP}}", "")
body = (f'<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>{data_hub.TITLE}</title>{css}'
        f'<body class="o-lang-ko"><div class="wp-site-blocks">{head}<div class="o-page-head"><div class="o-wrap"><h1 class="wp-block-post-title">{data_hub.TITLE}</h1></div></div>'
        f'<main class="o-page" style="max-width:var(--o-wrap)"><div class="wp-block-post-content">{strip(data_hub.render())}</div></main>{foot}</div>'
        "<script>document.querySelectorAll('.o-nav a').forEach(function(a){if(a.getAttribute('href').indexOf('/data/')>0)a.classList.add('is-on');});</script>")
(HERE / "data.html").write_text(body, encoding="utf-8")
print("ok", len(d))
