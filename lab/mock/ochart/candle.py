"""12-12 ETF 가격 그래프(캔들) 시안: 공개 글 1136의 실제 자료(site_backup)로 자체 캔들을 그림. python lab/mock/ochart/candle.py"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, ROOT)
from ondo.media import ochart  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
c = json.load(open(os.path.join(ROOT, "site_backup/posts/1136-etf-comparison-395160-0182r0-475300.json"), encoding="utf-8"))["content"]
dec = json.JSONDecoder()
figs = []
for m in re.finditer(r"var data = ", c):
    d, k = dec.raw_decode(c[m.end():])
    lay, _ = dec.raw_decode(c[m.end() + k:].split("var layout = ", 1)[1])
    name = lay["title"].rsplit(" - ", 1)[0]
    views = [{"name": t["name"], "labels": t["x"], "o": t["open"], "h": t["high"], "l": t["low"], "c": t["close"]} for t in d]
    figs.append(ochart.candle_html({"title": f"{name} 가격", "unit": "원", "source": "Yahoo Finance", "views": views}, with_script=False))
css = open(os.path.join(ROOT, "theme/ondo.css"), encoding="utf-8").read()
cells = "".join(f'<div style="flex:1 1 45%;max-width:48%;min-width:320px;margin:10px;box-sizing:border-box;">{f}</div>' for f in figs)
page = ('<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
        f"<style>{css}</style><body><main class=\"o-read\"><div class=\"wp-block-post-content\" style=\"padding:16px\">"
        "<h3>ETF 가격 그래프 - 자체 캔들 시안(글 1136 실제 자료)</h3>"
        f'<div style="display:flex;flex-wrap:wrap;justify-content:center;gap:10px;width:100%;margin:30px auto;">{cells}</div>'
        + ochart.script_html() + "</div></main>")
open(os.path.join(HERE, "candle.html"), "w", encoding="utf-8").write(page)
print("ok", len(figs))
