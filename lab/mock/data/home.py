"""12-12 홈 'ONDO DATA' 띠 시안: 실제 머리글·첫 화면·바닥글 + 바꾼 띠. python lab/mock/data/home.py"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent.parent
sys.path.insert(0, str(ROOT))
from site_pages import theme_push

OLD = '<section class="o-boardband o-ko">'
NEW = ('<section class="o-boardband o-ko"><div class="o-wrap"><div><span class="o-px">ONDO DATA</span>'
       '<p>직접 계산해 매일 갱신하는 시장 숫자 모음이에요. 코스피·S&amp;P 500은 지금 몇 도인지, 환율·금리는 지난 1년 중 어디쯤인지, 큰 폭락·급등은 언제였는지.</p>'
       '<p class="o-dl"><a href="https://ondo99.com/market-heat-index/">시장 체온계 →</a><a href="https://ondo99.com/ondo-board/">온도판 →</a>'
       '<a href="https://ondo99.com/market-events-timeline/">증시 폭락·급등 연표 →</a></p></div>'
       '<div class="o-scale" aria-hidden="true"></div><a class="o-btn" href="https://ondo99.com/data/">ALL DATA</a></div></section>')
CSS = ('.o-boardband p.o-dl{margin-top:12px;display:flex;gap:8px 20px;flex-wrap:wrap}'
       '.o-boardband p.o-dl a{font-weight:700;color:var(--o-ink);text-decoration:underline;text-underline-offset:3px}')


def swap(t):
    a = t.index(OLD)
    b = t.index("</section>", a) + len("</section>")
    return t[:a] + NEW + t[b:]


if __name__ == "__main__":
    strip = lambda t: t.replace("<!-- wp:html -->", "").replace("<!-- /wp:html -->", "")
    css = strip(theme_push.css_block())
    head = strip((ROOT / "theme/parts/header.html").read_text(encoding="utf-8")).replace("{{THERMO_INK}}", theme_push.svg(True))
    head = "\n".join(x for x in head.split("\n") if "category/energy/" not in x and "category/society/" not in x)
    front = (ROOT / "theme/templates/front-page.html").read_text(encoding="utf-8")
    front = front.split("<!-- wp:query")[0].split("\n", 1)[1]
    front = strip(swap(front)).replace("{{THERMO_INK}}", theme_push.svg(True))
    front = "\n".join(x for x in front.split("\n") if "category/energy/" not in x and "category/society/" not in x)
    foot = strip((ROOT / "theme/parts/footer.html").read_text(encoding="utf-8")).replace("{{MASCOT_STRIP}}", "")
    html = (f'<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>홈 시안</title>{css}<style>{CSS}</style>'
            f'<body class="o-lang-ko home"><div class="wp-site-blocks">{head}{front}</div></section>{foot}</div>')
    (HERE / "home.html").write_text(html, encoding="utf-8")
    print("ok")
