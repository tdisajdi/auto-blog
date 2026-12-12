"""시안(12-12): Plotly(3.6MB 스크립트) 대신 코드가 직접 그리는 SVG 그래프. 같은 spec(labels·series·unit·kind·title·source)을 받는다."""
import html
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
from ondo.media.charts import _series, valid  # noqa: E402

PALETTE = ["var(--o-navy-3)", "var(--o-warm)", "var(--o-cool)", "var(--o-ink-3)", "var(--o-hot)"]   # 사이트 색 이름(테마가 정의)


def _ticks(lo, hi, n=5):
    if hi == lo:
        hi = lo + 1
    raw = (hi - lo) / n
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw)
    a = math.floor(lo / step) * step
    out = []
    while a <= hi + step * 0.001:
        out.append(round(a, 10))
        a += step
    if out[-1] < hi:
        out.append(round(out[-1] + step, 10))
    return out


def _fmt(v, unit=""):
    if unit == "$":
        return f"${v:,.2f}"
    if unit in ("%", "%p") and float(v).is_integer() is False or unit in ("%", "%p") and abs(v) < 10 and v != 0:
        return f"{v:,.1f}{unit}"
    s = f"{v:,.2f}".rstrip("0").rstrip(".") if abs(v) < 100 else f"{v:,.0f}"
    return s + (unit if unit in ("%", "%p") else "")


def svg_chart(spec, w=440, h=270):
    if not valid(spec):
        return ""
    labels = [str(x) for x in spec["labels"]]
    series = _series(spec)
    unit = spec.get("unit", "")
    kind = spec.get("kind") or ("bar" if len(labels) <= 6 and len(series) > 1 or len(labels) <= 4 else "line")
    vals = [v for s in series for v in s["values"]]
    lo, hi = min(0, min(vals)), max(0, max(vals))
    ticks = _ticks(lo, hi)
    lo, hi = ticks[0], ticks[-1]
    L, R, T, B = 50, 10, 18, 30
    pw, ph = w - L - R, h - T - B
    y = lambda v: T + ph - (v - lo) / (hi - lo) * ph
    out = [f'<svg viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="{html.escape(spec.get("title", ""))}" '
           f'style="display:block;max-width:100%;height:auto;font-family:inherit;">']
    for t in ticks:
        out.append(f'<line x1="{L}" x2="{w - R}" y1="{y(t):.1f}" y2="{y(t):.1f}" style="stroke:{"var(--o-ink-3)" if t == 0 else "var(--o-line)"}" stroke-width="1"/>'
                   f'<text x="{L - 6}" y="{y(t) + 4:.1f}" text-anchor="end" font-size="12" style="fill:var(--o-ink-3)">{_fmt(t, unit)}</text>')
    n = len(labels)
    slot = pw / n
    for i, lab in enumerate(labels):
        out.append(f'<text x="{L + slot * (i + .5):.1f}" y="{h - 12}" text-anchor="middle" font-size="12" style="fill:var(--o-ink-3)">{html.escape(lab)}</text>')
    if kind == "bar":
        gw = slot * 0.74
        bw = gw / len(series)
        for si, s in enumerate(series):
            c = PALETTE[si % len(PALETTE)]
            for i, v in enumerate(s["values"]):
                x = L + slot * i + (slot - gw) / 2 + bw * si
                y0, y1 = sorted((y(0), y(v)))
                lab = _fmt(v, unit)
                ty = y0 - 4 if v >= 0 else y1 + 13
                out.append(f'<g><title>{html.escape(s["name"])} · {html.escape(labels[i])}: {lab}</title>'
                           f'<rect x="{x + 1:.1f}" y="{y0:.1f}" width="{bw - 2:.1f}" height="{max(y1 - y0, 1):.1f}" rx="2" style="fill:{c}"/>'
                           f'<text x="{x + bw / 2:.1f}" y="{ty:.1f}" text-anchor="middle" font-size="11" style="fill:var(--o-ink-2)">{lab}</text></g>')
    else:
        for si, s in enumerate(series):
            c = PALETTE[si % len(PALETTE)]
            pts = [(L + slot * (i + .5), y(v)) for i, v in enumerate(s["values"])]
            out.append(f'<polyline points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in pts)}" style="fill:none;stroke:{c}" stroke-width="2.5" stroke-linejoin="round"/>')
            for i, (a, b) in enumerate(pts):
                out.append(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="3.5" style="fill:{c}"><title>{html.escape(s["name"])} · {html.escape(labels[i])}: {_fmt(s["values"][i], unit)}</title></circle>')
            a, b = pts[-1]
            out.append(f'<text x="{a - 6:.1f}" y="{b - 8:.1f}" text-anchor="end" font-size="11" font-weight="700" style="fill:{c}">{_fmt(s["values"][-1], unit)}</text>')
    out.append("</svg>")
    legend = ""
    if len(series) > 1:
        legend = '<div style="display:flex;flex-wrap:wrap;gap:6px 16px;font-size:13px;color:var(--o-ink-2);margin:4px 0 0 4px;">' + "".join(
            f'<span><span style="display:inline-block;width:10px;height:10px;border-radius:2px;background:{PALETTE[i % len(PALETTE)]};margin-right:5px;"></span>{html.escape(s["name"])}</span>'
            for i, s in enumerate(series)) + "</div>"
    title = html.escape(spec.get("title", "데이터 그래프"))
    src = html.escape(spec.get("source", ""))
    return (f'<figure class="ondo-chart" style="margin:28px 0;">'
            f'<p style="font-weight:700;font-size:16px;margin:0 0 6px;">{title}</p>{"".join(out)}{legend}'
            +
            (f'<figcaption style="font-size:13px;color:var(--o-ink-3);margin-top:6px;">자료: {src}</figcaption>' if src else "") + "</figure>")


if __name__ == "__main__":
    line = {"title": "주당 1년 배당금 추이", "unit": "$", "kind": "line", "labels": ["2020", "2021", "2022", "2023", "2024", "2025"],
            "series": [{"name": "SCHD", "values": [0.6763, 0.75, 0.854, 0.8863, 0.995, 1.047]},
                       {"name": "VYM", "values": [2.906, 3.096, 3.252, 3.479, 3.495, 3.501]},
                       {"name": "DGRO", "values": [1.03, 1.072, 1.168, 1.316, 1.385, 1.451]}], "source": "Yahoo Finance"}
    bar = {"title": "달러 기준 vs 원화 기준 1년 수익률", "unit": "%", "kind": "bar", "labels": ["SPY", "QQQ", "GLD"],
           "series": [{"name": "달러 기준", "values": [8.9, 7.1, -14.8]}, {"name": "원화 기준", "values": [-1.4, -3.0, -22.9]},
                      {"name": "환율이 반대였다면", "values": [19.2, 17.3, -6.7]}], "source": "Yahoo Finance"}
    page = ('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<style>:root{' + open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tokens.css")).read() + '}</style>'
            '<body style="margin:0;padding:16px;font-family:var(--o-sans);background:var(--o-card);color:var(--o-ink);max-width:720px;">'
            + svg_chart(line) + svg_chart(bar) + "</body>")
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "svgmock.html")
    open(p, "w", encoding="utf-8").write(page)
    print(p, len(page), "bytes")
