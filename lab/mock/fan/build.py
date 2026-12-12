"""12-12 '온도 깔때기' 시안: 깃허브 실제 자료(fan.json, site_pages=boll-fandata)로 그림. python lab/mock/fan/build.py"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
D = json.load(open(os.path.join(HERE, "fan.json")))
N = lambda v: f"{v:,.0f}"
P = lambda v, c: f"{(v / c - 1) * 100:+.1f}%"
STEP = ["아주 잔잔", "잔잔", "보통", "조금 거침", "거침"]


def chart(d, key, w=400, h=240):
    cl = [c for _, c in d["closes"]]
    n, H = len(cl), 60
    g0 = next(i for i, (t, _) in enumerate(d["closes"]) if t >= d["ghost_from"])
    now, gh = d["now"], d["ghost"]
    ys = cl + [r[1] for r in now] + [r[5] for r in now] + [r[1] for r in gh] + [r[5] for r in gh]
    lo, hi = min(ys), max(ys)
    pad = (hi - lo) * .05
    lo, hi = lo - pad, hi + pad
    L, R, T, B = 42, 46, 12, 24
    X = lambda i: L + (w - L - R) * i / (n - 1 + H)
    Y = lambda v: T + (h - T - B) * (1 - (v - lo) / (hi - lo))
    c0 = cl[-1]
    xs0 = X(n - 1)

    def poly(rows, a, b, start, base):
        top = [(X(start), Y(base))] + [(X(start + r[0]), Y(r[a])) for r in rows]
        bot = [(X(start + r[0]), Y(r[b])) for r in reversed(rows)] + [(X(start), Y(base))]
        return " ".join(f"{x:.1f},{y:.1f}" for x, y in top + bot)
    gbase = cl[g0]
    ghost = poly(gh, 5, 1, g0, gbase)
    outer, inner = poly(now, 5, 1, n - 1, c0), poly(now, 4, 2, n - 1, c0)
    med = " ".join(f"{X(n - 1 + r[0]):.1f},{Y(r[3]):.1f}" for r in [[0, 0, 0, c0]] + now)
    line = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(cl))
    yc = Y(c0)
    ticks = ""
    step = 10 ** len(str(int((hi - lo) / 4))) / 10
    for m in (1, 2, 2.5, 5, 10):
        if (hi - lo) / (step * m) <= 6:
            step *= m
            break
    v = (int(lo / step) + 1) * step
    while v < hi:
        ticks += (f'<line x1="{L}" x2="{w - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="of-grid"/>'
                  f'<text x="{L - 6}" y="{Y(v) + 4:.1f}" text-anchor="end" class="of-ax">{N(v)}</text>')
        v += step
    months, prev = "", ""
    for i, (t, _) in enumerate(d["closes"]):
        if t[5:7] != prev and i > 3:
            months += f'<text x="{X(i):.1f}" y="{h - 7}" text-anchor="middle" class="of-ax">{int(t[5:7])}월</text>'
        prev = t[5:7]
    k = key
    return (f'<svg viewBox="0 0 {w} {h}" class="of-svg" role="img" aria-label="최근 6개월 종가와 60거래일 뒤 범위(온도 깔때기)">'
            f'<defs><pattern id="of-u{k}" width="5" height="5" patternUnits="userSpaceOnUse"><rect width="5" height="5" fill="#fffdf7"/><rect x="1" y="1" width="2" height="2" fill="#ec4a37"/></pattern>'
            f'<pattern id="of-d{k}" width="5" height="5" patternUnits="userSpaceOnUse"><rect width="5" height="5" fill="#fffdf7"/><rect x="1" y="1" width="2" height="2" fill="#3d6dff"/></pattern>'
            f'<clipPath id="of-cu{k}"><rect x="0" y="0" width="{w}" height="{yc:.1f}"/></clipPath>'
            f'<clipPath id="of-cd{k}"><rect x="0" y="{yc:.1f}" width="{w}" height="{h}"/></clipPath></defs>'
            + ticks
            + f'<rect x="{xs0:.1f}" y="{T}" width="{w - R - xs0:.1f}" height="{h - T - B}" class="of-fut"/>'
            + f'<polygon points="{ghost}" class="of-ghost"/>'
            + f'<g clip-path="url(#of-cu{k})"><polygon points="{outer}" fill="url(#of-u{k})" class="of-out"/><polygon points="{inner}" fill="#ec4a37" class="of-in"/></g>'
            + f'<g clip-path="url(#of-cd{k})"><polygon points="{outer}" fill="url(#of-d{k})" class="of-out"/><polygon points="{inner}" fill="#3d6dff" class="of-in"/></g>'
            + f'<polygon points="{outer}" class="of-edge"/><polyline points="{med}" class="of-med"/>'
            + f'<polyline points="{line}" class="of-line"/><line x1="{xs0:.1f}" x2="{xs0:.1f}" y1="{T}" y2="{h - B}" class="of-today"/>'
            + f'<rect x="{xs0 - 4:.1f}" y="{yc - 4:.1f}" width="8" height="8" class="of-dot"/>'
            + f'<text x="{w - R + 4}" y="{Y(now[-1][5]) + 4:.1f}" class="of-end">{N(now[-1][5])}</text>'
            + f'<text x="{w - R + 4}" y="{Y(now[-1][1]) + 4:.1f}" class="of-end">{N(now[-1][1])}</text>'
            + f'<text x="{xs0 + 4:.1f}" y="{T + 11}" class="of-tag">TODAY</text>'
            + f'<text x="{w - R - 2}" y="{h - 7}" text-anchor="end" class="of-ax">+60거래일</text>'
            + months + "</svg>")


def card(key, name):
    d = D[key]
    c, r = d["close"], d["now"][-1]
    s = d["score"]
    hit = sum(x[1] for x in s)
    ho, to = d["hit_old"]
    g_end = d["ghost"][-1]
    side = "안에 들어왔습니다" if g_end[1] <= c <= g_end[5] else ("아래로 벗어났습니다" if c < g_end[1] else "위로 벗어났습니다")
    gf = d["ghost_from"]
    cells = "".join(f'<i class="{"of-ok" if ok else "of-no"}" title="{t}"></i>' for t, ok in s)
    return (f'<div class="obb-card"><div class="obb-head">{name}<span>ONDO FUNNEL · {d["date"].replace("-", ".")}</span></div><div class="obb-body">'
            + chart(d, key)
            + '<p class="obb-key"><i class="of-k1"></i>종가<i class="of-k2"></i>10번 중 5번<i class="of-k3"></i>10번 중 8번<i class="of-k4"></i>60일 전에 그린 깔때기</p>'
            + f'<p class="of-big">60거래일 뒤, 비슷했던 과거 <b>10번 중 8번</b>은<br><span>{N(r[1])} ~ {N(r[5])}</span> <em>지금보다 {P(r[1], c)} ~ {P(r[5], c)}</em></p>'
            + '<table class="obb-tbl">'
            + f'<tr><td>10번 중 5번</td><td>{N(r[2])} ~ {N(r[4])} ({P(r[2], c)} ~ {P(r[4], c)})</td></tr>'
            + f'<tr><td>한가운데</td><td>{N(r[3])} ({P(r[3], c)})</td></tr>'
            + f'<tr><td>지금 흔들림<small>밴드 폭 5단계 중</small></td><td>{d["quint"] + 1}단계 · {STEP[d["quint"]]}</td></tr>'
            + f'<tr><td>비교한 과거 날<small>흔들림이 같은 단계였던 날</small></td><td>{d["cnt"]:,}일</td></tr></table>'
            + f'<h3 class="obb-h3 of-h3">성적표: 60일 전 깔때기, 맞았나?</h3>'
            + f'<div class="of-grid-sc" aria-label="지난 1년 날마다 맞음·빗나감">{cells}</div>'
            + '<p class="obb-key"><i class="of-ok"></i>10번 중 8번 범위 안<i class="of-no"></i>벗어남 (칸 하나 = 거래일 하루, 왼쪽 위가 1년 전)</p>'
            + '<table class="obb-tbl">'
            + f'<tr><td>지난 1년</td><td>{hit}/{len(s)}일 · {hit / len(s) * 100:.0f}%</td></tr>'
            + f'<tr><td>그 전 기록<small>{"1995" if key == "spx" else "2006"}~작년, 5거래일마다</small></td><td>{ho / to * 100:.0f}%</td></tr>'
            + '<tr><td>목표</td><td>80%</td></tr></table>'
            + f'<p class="obb-tog">{int(gf[5:7])}월 {int(gf[8:])}일에 그린 깔때기({N(g_end[1])} ~ {N(g_end[5])})에서 오늘 종가 {N(c)}는 {side}.</p>'
            + "</div></div>")


CSS = open(os.path.join(ROOT, "ondo", "boll.py"), encoding="utf-8").read().split('CSS = """', 1)[1].split('"""', 1)[0]
CSS += """<style>
.of-svg{width:100%;height:auto;display:block}
.of-grid{stroke:var(--o-line);stroke-width:1;stroke-dasharray:2 3}
.of-ax{font-size:11px;fill:var(--o-ink-3)}
.of-fut{fill:var(--o-paper)}
.of-ghost{fill:none;stroke:var(--o-ink-3);stroke-width:1.2;stroke-dasharray:3 3}
.of-out{opacity:.9}
.of-in{opacity:.28}
.of-edge{fill:none;stroke:var(--o-ink);stroke-width:1.2}
.of-med{fill:none;stroke:var(--o-ink);stroke-width:1.5;stroke-dasharray:2 3}
.of-line{fill:none;stroke:var(--o-ink);stroke-width:2}
.of-today{stroke:var(--o-ink);stroke-width:1;stroke-dasharray:1 3}
.of-dot{fill:var(--o-mild);stroke:var(--o-ink);stroke-width:1.5}
.of-end{font-size:11px;font-weight:700;fill:var(--o-ink)}
.of-tag{font-family:var(--o-px,monospace);font-size:9px;letter-spacing:.1em;fill:var(--o-ink-2)}
.obb-key .of-k1{background:var(--o-ink);height:3px}
.obb-key .of-k2{background:rgba(236,74,55,.35);border:1px solid var(--o-ink)}
.obb-key .of-k3{background:radial-gradient(circle,#ec4a37 35%,#fffdf7 40%) 0 0/4px 4px;border:1px solid var(--o-ink)}
.obb-key .of-k4{border:1.5px dashed var(--o-ink-3)}
.of-big{font-size:14.5px;line-height:1.6;margin:6px 0 12px;padding:10px 12px;border:2px solid var(--o-ink);background:var(--o-paper)}
.of-big span{font-family:'Galmuri11',var(--o-px),monospace;font-weight:700;font-size:24px;letter-spacing:-.01em}
.of-big em{display:block;font-style:normal;color:var(--o-ink-2);font-size:13.5px}
.obb .of-h3{font-size:16px!important;line-height:1.4;margin:18px 0 8px}
.obb-tbl td:first-child{min-width:7.5em}
@media(max-width:520px){.of-big span{font-size:20px}.obb-tbl td:last-child{white-space:normal}.of-ax,.of-end{font-size:12px}}
.of-grid-sc{display:grid;grid-template-columns:repeat(26,1fr);gap:2px;margin:4px 0 6px}
.of-grid-sc i,.obb-key i.of-ok,.obb-key i.of-no{display:block;aspect-ratio:1;border:1px solid var(--o-ink)}
.obb-key i.of-ok,.obb-key i.of-no{display:inline-block;width:9px;height:9px}
.of-ok{background:var(--o-navy-3)}
.of-no{background:var(--o-card)}
</style>"""
HOW = ('<p class="obb-how"><b>어떻게 그렸나</b> 1985년(코스피 1996년) 이후 모든 거래일 가운데, 그날의 볼린저밴드 폭(20일 흔들림)이 '
       '지금과 같은 단계(5단계로 나눔)였던 날들을 모아 그 뒤 5·10·…·60거래일에 지수가 얼마나 움직였는지 줄 세웠습니다. '
       '진한 띠는 그 가운데 10번 중 5번(25~75%), 도트 띠는 10번 중 8번(10~90%)이 들어간 범위를 오늘 종가에 옮긴 것이고, '
       '오늘 종가보다 위는 빨강, 아래는 파랑입니다. 점선 윤곽은 60거래일 전에 같은 방법으로 그렸던 깔때기입니다.</p>'
       '<p class="obb-how"><b>한계</b> 깔때기는 예측이 아니라 과거 기록입니다. 그날 이전 자료만 써서 다시 그려 보면 1995년 이후 S&amp;P 500은 78%, '
       '코스피는 86%가 10번 중 8번 범위 안에 들어왔지만, 역사에 드문 급등락이 이어지는 해에는 크게 빗나갑니다(아래 성적표). '
       '배당을 뺀 지수 종가(Yahoo Finance)이며 매일 아침 다시 계산합니다. 매수·매도 권유가 아닙니다.</p>')
css = open(os.path.join(ROOT, "theme/ondo.css"), encoding="utf-8").read()
page = ('<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
        f'<style>{css}</style>{CSS}<body><main class="o-read" style="max-width:1100px;margin:0 auto;padding:16px">'
        '<section class="obb"><h2 class="obb-h">온도 깔때기: 60거래일 뒤, 과거엔 어디쯤 있었나</h2>'
        '<p class="obb-lead">지금처럼 흔들리던 과거의 날들이 석 달 뒤 어디에 있었는지 모아 오늘 종가에서 펼쳤습니다. '
        '맞히려는 그림이 아니라 기록이고, 매일 아침 지난 깔때기가 맞았는지도 채점해 공개합니다.</p>'
        '<div class="obb-grid2">' + card("spx", "S&amp;P 500") + card("kospi", "코스피") + "</div>" + HOW + "</section></main>")
open(os.path.join(HERE, "fan.html"), "w", encoding="utf-8").write(page)
print("ok")
