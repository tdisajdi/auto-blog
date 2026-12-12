"""홈 'ONDO DATA' 띠(12-12). front-page.html의 {{DATA_BAND}}를 theme_push.fill()이 채운다.
줄무늬 = S&P 500 달마다 체온(lab/heat.json, 없으면 시안 때 저장본 lab/mock/heat/heat.json - 30년 줄무늬라 한두 달 늦어도 모양이 같음)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COL = ["#3d6dff", "#2bb3c0", "#f4c44e", "#ff8a3d", "#ec4a37"]
H = "https://ondo99.com"
LINKS = [("market-heat-index", "시장 체온계", "코스피·S&amp;P 500은 지금 몇 도"),
         ("ondo-board", "온도판", "환율·금리·유가가 1년 중 어디쯤"),
         ("market-events-timeline", "증시 폭락·급등 연표", "블랙먼데이부터 15번의 큰 사건")]


def months():
    for p in (ROOT / "lab/heat.json", ROOT / "lab/mock/heat/heat.json"):
        if p.exists():
            d = json.loads(p.read_text(encoding="utf-8"))
            d = d.get("data", d)
            try:
                return d["detail"]["^GSPC"]["months"]
            except (KeyError, TypeError):
                continue
    return []


def stripe(m):
    n = len(m)
    rects = "".join(f'<rect x="{i}" width="1.05" height="1" fill="{COL[min(4, int(t // 20))]}"/>' for i, (_, t) in enumerate(m))
    yrs = "".join(f'<span style="left:{i / n * 100:.1f}%">{d[:4]}</span>' for i, (d, _) in enumerate(m)
                  if d[5:7] == "01" and d[:4] in ("1995", "2005", "2015", "2025") and 0.04 < i / n < 0.96)
    return (f'<svg viewBox="0 0 {n} 1" preserveAspectRatio="none" shape-rendering="crispEdges" aria-hidden="true">{rects}</svg>'
            f'<span class="o-db-yrs">{yrs}</span><span class="o-db-cap">S&amp;P 500 · {m[0][0][:4]}년부터 달마다 잰 체온 '
            '<em><i style="background:#3d6dff"></i>차가움 <i style="background:#ec4a37"></i>뜨거움</em></span>')


def html():
    m = months()
    links = "".join(f'<li><a href="{H}/{s}/"><b>{t}</b><span>{d}</span></a></li>' for s, t, d in LINKS)
    fig = (f'<a class="o-db-fig" href="{H}/market-heat-index/" aria-label="시장 체온계 보기"><span class="o-px o-db-tag">HEAT STRIPE</span>{stripe(m)}</a>'
           if m else "")
    return ('<section class="o-databand o-ko"><div class="o-wrap"><div class="o-db-txt">'
            '<span class="o-px o-db-kick">ONDO DATA</span><h2>시장은 지금 몇 도일까요?</h2>'
            '<p>공개 데이터로 직접 계산해 매일 갱신하는 시장 숫자 모음이에요. 해석은 덧붙이지 않고 숫자만 보여 드립니다.</p>'
            f'<ul class="o-db-links">{links}</ul><a class="o-btn" href="{H}/data/">ALL DATA</a></div>{fig}</div></section>')


CSS = """
.o-databand { margin-top: 64px; background: #fff; border-top: 1px solid var(--o-line); border-bottom: 1px solid var(--o-line); }
.o-databand .o-wrap { display: grid; grid-template-columns: minmax(0, 5fr) minmax(0, 6fr); gap: 56px; align-items: center; padding-top: 52px; padding-bottom: 56px; }
.o-db-kick { color: #c2410c; font-size: 13px; display: block; margin-bottom: 10px; }
.o-databand h2 { font-family: var(--o-sans); font-size: 30px; line-height: 1.3; font-weight: 800; letter-spacing: -.01em; margin: 0 0 10px; color: var(--o-ink); }
.o-databand p { margin: 0; color: #3d4757; font-size: 16px; line-height: 1.65; text-wrap: balance; }
.o-db-links { list-style: none; margin: 22px 0 28px; padding: 0; border-top: 2px solid var(--o-ink); }
.o-db-links li { border-bottom: 1px solid var(--o-line); margin: 0; }
.o-db-links a { display: flex; align-items: baseline; gap: 12px; padding: 13px 2px; text-decoration: none !important; color: var(--o-ink) !important; }
.o-db-links b { font-size: 16px; font-weight: 700; white-space: nowrap; }
.o-db-links span { color: var(--o-ink-3); font-size: 14px; }
.o-db-links a::after { content: "→"; margin-left: auto; font-weight: 700; transition: transform .15s; }
.o-db-links a:hover b { color: #c2410c; text-decoration: underline; text-underline-offset: 3px; }
.o-db-links a:hover::after { transform: translateX(3px); color: #c2410c; }
.o-db-fig { display: block; position: relative; background: var(--o-card); border: 2px solid var(--o-ink); box-shadow: 6px 6px 0 var(--o-ink); padding: 40px 22px 18px; text-decoration: none !important; color: var(--o-ink) !important; transition: transform .15s, box-shadow .15s; }
.o-db-fig:hover { transform: translate(2px, 2px); box-shadow: 4px 4px 0 var(--o-ink); }
.o-db-tag { position: absolute; top: -2px; left: -2px; background: var(--o-ink); color: #fff; font-size: 11px; letter-spacing: .08em; padding: 5px 9px; }
.o-db-fig svg { display: block; width: 100%; height: 170px; outline: 1.5px solid var(--o-ink); }
.o-db-yrs { position: relative; display: block; height: 22px; margin-top: 8px; font-size: 12px; color: var(--o-ink-3); font-variant-numeric: tabular-nums; }
.o-db-yrs span { position: absolute; transform: translateX(-50%); }
.o-db-cap { display: block; font-size: 13px; color: var(--o-ink-2); margin-top: 4px; }
.o-db-cap em { font-style: normal; white-space: nowrap; }
.o-db-cap i { display: inline-block; width: 10px; height: 10px; margin: 0 4px 0 10px; vertical-align: -1px; }
@media (max-width: 860px) {
  .o-databand .o-wrap { display: flex; flex-direction: column; align-items: stretch; gap: 0; padding-top: 40px; padding-bottom: 44px; }
  .o-db-txt { display: contents; }
  .o-db-kick, .o-databand h2, .o-databand p { order: 1; }
  .o-db-fig { order: 2; margin-top: 24px; }
  .o-db-links { order: 3; margin: 28px 0 24px; }
  .o-databand .o-btn { order: 4; align-self: flex-start; }
  .o-databand h2 { font-size: 24px; }
  .o-db-links span { display: none; }
  .o-db-fig { padding: 36px 16px 14px; box-shadow: 4px 4px 0 var(--o-ink); }
  .o-db-fig svg { height: 110px; }
}
"""
