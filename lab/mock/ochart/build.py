"""시안(12-12): 지금 그래프(Plotly + 테마 도트 손질) vs 자체 그래프(ochart) - 같은 자료(공개 글 1129·900)."""
import os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, ROOT)
from ondo.media import charts, ochart

HERE = os.path.dirname(os.path.abspath(__file__))
bar = {"title": "달러 기준 vs 원화 기준 1년 수익률", "unit": "%", "kind": "bar", "labels": ["SPY", "QQQ", "GLD"],
       "series": [{"name": "달러 기준", "values": [8.9, 7.1, -14.8]}, {"name": "원화 기준", "values": [-1.4, -3.0, -22.9]},
                  {"name": "환율이 반대였다면", "values": [19.2, 17.3, -6.7]}], "source": "Yahoo Finance"}
line = {"title": "주당 1년 배당금 추이", "unit": "$", "kind": "line", "labels": ["2020", "2021", "2022", "2023", "2024", "2025"],
        "series": [{"name": "SCHD", "values": [0.6763, 0.75, 0.854, 0.8863, 0.995, 1.047]},
                   {"name": "VYM", "values": [2.906, 3.096, 3.252, 3.479, 3.495, 3.501]},
                   {"name": "DGRO", "values": [1.03, 1.072, 1.168, 1.316, 1.385, 1.451]}], "source": "Yahoo Finance"}
css = open(os.path.join(ROOT, "theme", "ondo.css"), encoding="utf-8").read()
single = open(os.path.join(ROOT, "theme", "templates", "single.html"), encoding="utf-8").read()
i = single.index("(function(){\n var INK='#18202c', LINE='#e3dccb'")
px = single[i:single.index("})();", i) + 5]
charts.PLOTLY_SRC = "plotly.min.js"
def page(which):
    body = (charts.plotly_html(bar) + charts.plotly_html(line)) if which == "now" else (ochart.chart_html(bar) + ochart.chart_html(line))
    extra = f"<script>{px}</script>" if which == "now" else ""
    return ('<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<style>{css}</style><body style="margin:0;background:var(--o-paper)"><main class="o-read" style="max-width:720px;margin:0 auto;padding:16px">'
            f'<div class="wp-block-post-content"><p style="font-weight:700">{"지금(Plotly 3.6MB + 테마 손질)" if which == "now" else "자체 그래프(외부 스크립트 없음)"}</p>{body}</div></main>{extra}</body></html>')
for w in ("now", "own"):
    open(os.path.join(HERE, f"{w}.html"), "w", encoding="utf-8").write(page(w))
print("ok")
