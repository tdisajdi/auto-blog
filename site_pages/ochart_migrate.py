"""공개 글의 Plotly 그래프를 자체 그래프(ondo/media/ochart.py)로 바꾸기(12-12 사용자 '일단 적용하고').

  python site_pages/upload.py ochart-check:all        바꿀 곳만 셈(안 올림)
  python site_pages/upload.py ochart:all              공개 글 전부(한·영) 바꿈
  python site_pages/upload.py ochart:1129-900         그 글만
  python site_pages/upload.py ochart:drafts           임시글 전부(공개 전 글도 자체 그래프로)
- charts.plotly_html이 만든 그래프(id ondo_chart_…)만 바꾼다. ETF 기간 버튼 그래프(visuals.py)·T8 연표는 건드리지 않음(2단계).
- 이미 자체 그래프인 글은 그 자료로 최신 코드로 다시 그림 → ochart.py를 고친 뒤 이 명령 한 번이면 모든 글이 새 판.
- 바꾸기 전 본문은 lab/patches/ochart_backup/<글번호>.html에 남긴다(되돌리기용, 워크플로가 커밋).
- 글자·숫자는 하나도 바꾸지 않음: 그래프 밖 본문이 달라지면 멈춤.
"""
import html as H
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from ondo.media import ochart  # noqa: E402

PLOTLY_FIG = re.compile(r'<figure class="ondo-chart"[^>]*>\s*<div id="ondo_chart_[0-9a-f]+".*?</figure>', re.S)
OWN_FIG = re.compile(r'<figure class="ondo-chart o-chart".*?</figure>', re.S)
OWN_TAIL = re.compile(r'\s*(<style>figure\.o-chart.*?</style>)?\s*<script type="text/plain" class="o-ch-js">.*?</script>'
                      r'\s*<script>\(function\(\)\{if\(window\.__ochart\).*?</script>', re.S)
# 12-12 ETF 가격 그래프(visuals.py 옛판: Plotly 캔들 + 월봉/주봉 버튼 + 스크립트, 워드프레스가 스크립트 앞에 <p>를 넣기도 함)
ETF_FIG = re.compile(r'<div id="chart_(\w+)"[^>]*></div>.*?initPlotly_\1\);\s*\}\}\)\(\);</script>(?:</p>)?', re.S)
CAP_SRC = re.compile(r" · 자료: (.*?)</figcaption>", re.S)


def _amp(s):
    return s.replace("&#038;", "&").replace("&amp;", "&")


def spec_from_plotly(fig):
    """Plotly 그래프 덩어리 → spec. 못 읽으면 None."""
    i = fig.find("Plotly.newPlot(gd,")
    if i < 0:
        return None
    dec = json.JSONDecoder()
    try:
        data, k = dec.raw_decode(_amp(fig[i + len("Plotly.newPlot(gd,"):]))
        rest = _amp(fig[i + len("Plotly.newPlot(gd,"):])[k:].lstrip(",")
        layout, _ = dec.raw_decode(rest)
    except ValueError:
        return None
    if not data:
        return None
    yt = (layout.get("yaxis") or {}).get("title", "")
    unit = yt.get("text", "") if isinstance(yt, dict) else (yt or "")
    t = layout.get("title", "")
    title = t.get("text", "") if isinstance(t, dict) else (t or "")
    m = CAP_SRC.search(fig)
    return {"title": title, "kind": "bar" if data[0].get("type") == "bar" else "line", "unit": unit,
            "labels": data[0].get("x") or [],
            "series": [{"name": d.get("name", ""), "values": d.get("y") or []} for d in data],
            "source": H.unescape(m.group(1)).strip() if m else ""}


def spec_from_etf(block):
    """옛 ETF 캔들 덩어리 → candle spec(한국어·영어판 구분). 못 읽으면 None."""
    dec = json.JSONDecoder()
    i = block.find("var data = ")
    if i < 0:
        return None
    try:
        data, k = dec.raw_decode(_amp(block[i + 11:]))
        lay, _ = dec.raw_decode(_amp(block[i + 11:])[k:].split("var layout = ", 1)[1])
    except (ValueError, IndexError):
        return None
    t = lay.get("title", "")
    t = t.get("text", "") if isinstance(t, dict) else t
    name = t.rsplit(" - ", 1)[0]
    en = not re.search(r"[가-힣]", name + "".join(str(d.get("name", "")) for d in data))
    yt = str((lay.get("yaxis") or {}).get("title", ""))
    unit = "$" if "$" in yt else ("₩" if en else "원")
    views = [{"name": d.get("name", ""), "labels": d.get("x") or [], "o": d.get("open") or [], "h": d.get("high") or [],
              "l": d.get("low") or [], "c": d.get("close") or []} for d in data if d.get("type") == "candlestick"]
    return {"title": f"{name} price" if en else f"{name} 가격", "unit": unit, "source": "Yahoo Finance",
            "views": views, "lang": "en" if en else "ko"}


def spec_from_own(fig):
    m = re.search(r'<script type="application/json" class="o-ch-data">(.*?)</script>', fig, re.S)
    if not m:
        return None
    try:
        d = json.loads(_amp(m.group(1)).replace("<\\/", "</"))
    except ValueError:
        return None
    s = CAP_SRC.search(fig)
    sp = {"title": d.get("title", ""), "kind": d.get("kind"), "unit": d.get("unit", ""), "labels": d.get("labels", []),
          "series": d.get("series", []), "source": H.unescape(s.group(1)).strip() if s else ""}
    if d.get("kind") == "candle":
        sp.update(views=d.get("views", []), words=d.get("words"),
                  lang="en" if (d.get("words") or {}).get("o") == "Open" else "ko")
    return sp


def convert(content):
    """(새 본문, 바꾼 수, 문제 목록). 스크립트는 글에 한 번만 둔다."""
    probs, n = [], 0
    content = OWN_TAIL.sub("", content)          # 옛 자체 그래프 스크립트는 걷고 아래에서 한 번만 다시 넣음

    def plot(m):
        nonlocal n
        sp = spec_from_plotly(m.group(0))
        out = ochart.figure_html(sp) if sp else ""
        if not out:
            probs.append("그래프 자료를 못 읽음: " + m.group(0)[:80])
            return m.group(0)
        n += 1
        return out

    def own(m):
        nonlocal n
        sp = spec_from_own(m.group(0))
        out = (ochart.candle_html(sp, with_script=False) if sp.get("kind") == "candle" else ochart.figure_html(sp)) if sp else ""
        if not out:
            probs.append("자체 그래프 자료를 못 읽음: " + m.group(0)[:80])
            return m.group(0)
        n += 1
        return out

    new = OWN_FIG.sub(own, content)             # 자체 그래프 먼저(방금 바꾼 Plotly를 두 번 세지 않게)
    new = PLOTLY_FIG.sub(plot, new)

    def etf(m):
        nonlocal n
        sp = spec_from_etf(m.group(0))
        out = ochart.candle_html(sp, with_script=False) if sp else ""
        if not out:
            probs.append("ETF 가격 그래프 자료를 못 읽음: " + m.group(0)[:80])
            return m.group(0)
        n += 1
        return out

    new = ETF_FIG.sub(etf, new)
    if n:
        last = [m.end() for m in OWN_FIG.finditer(new)][-1]
        new = new[:last] + ochart.script_html() + new[last:]
    return new, n, probs


def _outside(h):
    """그래프 밖 본문(그래프·스크립트 뺀 글자) - 바꾸기 전후가 같아야 함."""
    h = OWN_TAIL.sub("", h)
    h = PLOTLY_FIG.sub("", h)
    h = ETF_FIG.sub("", h)
    h = OWN_FIG.sub("", h)
    return re.sub(r"\s+", " ", h).strip()


def _posts(ids, h, base):
    import requests
    if ids in (["all"], ["drafts"]):
        out, page = [], 1
        while True:
            r = requests.get(base, headers=h, params={"status": "publish" if ids == ["all"] else "draft", "number": 100, "page": page, "context": "edit",
                                                     "fields": "ID,status,content,URL"}, timeout=60)
            got = (r.json() or {}).get("posts", []) if r.ok else []
            out += got
            if len(got) < 100:
                return out
            page += 1
    res = []
    for i in ids:
        r = requests.get(base + i, headers=h, params={"context": "edit", "fields": "ID,status,content,URL"}, timeout=30)
        if r.ok:
            res.append(r.json())
        else:
            print(f"{i}: 글 받기 실패 {r.status_code}")
    return res


def main(arg, apply=True):
    import requests
    import blog_engine as be
    h = {"Authorization": f"Bearer {be.WP_OAUTH_TOKEN}"}
    base = f"https://public-api.wordpress.com/rest/v1.1/sites/{be.WP_SITE_ID}/posts/"
    ids = [arg] if arg in ("all", "drafts") else arg.split("-")
    bad, done = 0, 0
    bdir = os.path.join(ROOT, "lab", "patches", "ochart_backup")
    for p in _posts(ids, h, base):
        c = p.get("content") or ""
        if "ondo_chart_" not in c and "o-chart" not in c and "initPlotly_" not in c:
            continue
        new, n, probs = convert(c)
        if _outside(c) != _outside(new):
            probs.append("그래프 밖 본문이 달라짐")
        if not n and not probs:
            continue        # 12-12 1303: 바꿀 수 없는 다른 그래프(ETF 백테스트 Plotly 등)만 있는 글 - 건너뜀
        if probs:
            bad += 1
            print(f"{p['ID']}: 멈춤 {probs or '바꿀 그래프 없음'}")
            continue
        print(f"{p['ID']}: 그래프 {n}개 {'바꿈' if apply else '바꿀 수 있음'} ({len(c)}→{len(new)}자) {p.get('URL')}")
        if not apply:
            continue
        os.makedirs(bdir, exist_ok=True)
        bp = os.path.join(bdir, f"{p['ID']}.html")
        if not os.path.exists(bp):        # 처음 본문만 남김(다시 돌려도 덮지 않음)
            open(bp, "w", encoding="utf-8").write(c)
        r2 = requests.post(base + str(p["ID"]), headers=h, data={"content": new}, timeout=60)
        st = (r2.json() or {}).get("status") if r2.ok else r2.text[:200]
        if r2.ok and st == p["status"]:
            done += 1
        else:
            bad += 1
            print(f"{p['ID']}: 올리기 실패 {r2.status_code} {st}")
    print(f"끝: 바꿈 {done} / 문제 {bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else ""
    sys.exit(main(a.split(":", 1)[1], apply=a.startswith("ochart:")) if ":" in a else (print(__doc__) or 1))
