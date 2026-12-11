"""온도판 '볼린저밴드로 본 지금' 칸 (12-11 사용자 제안 'S&P 500·코스피 볼린저밴드 + 현 상황 설명').
- 계산: 20거래일 평균 ± 2 표준편차(모집단). %B = (종가 - 하단) / (상단 - 하단). 밴드 폭 = (상단 - 하단) / 평균.
- 설명 문장은 숫자를 말로 옮긴 것만(오른다/내린다·사라/팔라 같은 예측·판단 없음 - DECISIONS 11-11 온도판 원칙).
- 그래프는 서버에서 그린 SVG(스크립트 없음 - 12-11 워드프레스 & 바꿈 문제와 무관, 검색도 읽음).
실행: python site_pages/upload.py boll(-local)  → lab/boll.json, lab/boll.html"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TICKERS = [("^GSPC", "S&P 500", "spx"), ("^KS11", "코스피", "kospi")]
N, K, SHOW = 20, 2.0, 126          # 20일·2표준편차·그래프는 최근 약 6개월


def bands(closes):
    """closes: [(날짜, 종가)] 날짜순 → 같은 길이의 [(날짜, 종가, 평균, 상단, 하단)] (앞 19일은 평균 없음 → 뺌)."""
    out = []
    for i in range(N - 1, len(closes)):
        w = [v for _, v in closes[i - N + 1:i + 1]]
        m = sum(w) / N
        sd = (sum((v - m) ** 2 for v in w) / N) ** 0.5
        out.append((closes[i][0], closes[i][1], m, m + K * sd, m - K * sd))
    return out


def stats(closes):
    b = bands(closes)
    if len(b) < 260:
        return None
    d, c, m, up, lo = b[-1]
    pb = (c - lo) / (up - lo) if up > lo else 0.5
    widths = [(u - l) / mm * 100 for _, _, mm, u, l in b[-1260:]]
    wd = widths[-1]
    rank = round(sum(1 for x in widths if x <= wd) / len(widths) * 100)
    last20 = b[-20:]
    below = sum(1 for _, cc, _, _, ll in last20 if cc < ll)
    above = sum(1 for _, cc, _, uu, _ in last20 if cc > uu)
    streak, side = 0, None                      # 오늘까지 며칠 연속 밴드 밖/안
    for _, cc, _, uu, ll in reversed(b):
        s = "below" if cc < ll else "above" if cc > uu else "in"
        if side is None:
            side = s
        if s != side:
            break
        streak += 1
    return {"date": d, "close": round(c, 2), "mid": round(m, 2), "up": round(up, 2), "lo": round(lo, 2),
            "pb": round(pb, 2), "width": round(wd, 1), "width_rank": rank, "below20": below, "above20": above,
            "side": side, "streak": streak, "years": round(len(widths) / 252, 1),
            "chart": [(x[0], round(x[1], 2), round(x[2], 2), round(x[3], 2), round(x[4], 2)) for x in b[-SHOW:]]}


def _n(v):
    return f"{v:,.0f}" if v >= 1000 else f"{v:,.2f}"


def sentences(name, s):
    """숫자를 말로만 - 예측·판단 낱말 없음."""
    gap = (s["close"] / s["mid"] - 1) * 100
    where = ("밴드 아래쪽 바깥(하단보다 낮음)" if s["pb"] < 0 else "밴드 위쪽 바깥(상단보다 높음)" if s["pb"] > 1 else
             "밴드 안 아래쪽" if s["pb"] < 0.35 else "밴드 안 위쪽" if s["pb"] > 0.65 else "밴드 안 가운데쯤")
    out = [f"{name} 종가({_n(s['close'])})는 20거래일 평균({_n(s['mid'])})보다 {abs(gap):.1f}% {'아래' if gap < 0 else '위'}입니다. "
           f"%B {s['pb']:.2f}, {where}입니다."]
    wide = ("넓은 편" if s["width_rank"] >= 70 else "좁은 편" if s["width_rank"] <= 30 else "중간쯤")
    out.append(f"밴드 폭은 평균의 {s['width']:.1f}%이고, 최근 {s['years']:g}년 중 {s['width_rank']}번째 백분위({wide})입니다. "
               "폭이 넓을수록 최근 20거래일 등락이 컸다는 뜻입니다.")
    if s["side"] != "in":
        out.append(f"{s['streak']}거래일 연속 밴드 {'아래' if s['side'] == 'below' else '위'} 바깥에서 마감했습니다.")
    out.append(f"최근 20거래일 가운데 하단 아래 마감 {s['below20']}일, 상단 위 마감 {s['above20']}일.")
    return out


def others(s):
    """함께 보는 지표: (이름, 지금 값, 흔히 쓰는 기준으로 본 지금 위치). 기준은 관례를 옮긴 것이지 신호가 아님."""
    rows, c = [], s["close"]
    if s.get("rsi") is not None:
        r = s["rsi"]
        pos = ("70 이상('과열'이라 부르는 구간)" if r >= 70 else "30 이하('침체'라 부르는 구간)" if r <= 30 else
               "30~70 사이(보통 구간), 50보다 아래" if r < 50 else "30~70 사이(보통 구간), 50보다 위")
        rows.append(("RSI(14일)", f"{r:.0f}", pos))
    if s.get("ma50"):
        for k, lab in (("ma50", "50일 이동평균"), ("ma200", "200일 이동평균")):
            g = (c / s[k] - 1) * 100
            trend = "4주 전보다 올라감" if s[k] > s[k + "_prev"] else "4주 전보다 내려감"
            rows.append((lab, _n(s[k]), f"종가가 {abs(g):.1f}% {'위' if g >= 0 else '아래'} · 평균선은 {trend}"))
        rows.append(("50일선과 200일선", "", "50일선이 200일선보다 " + ("위('정배열'이라 부름)" if s["ma50"] > s["ma200"] else "아래('역배열'이라 부름)")))
    if s.get("vol_ratio"):
        v = s["vol_ratio"]
        rows.append(("거래량", f"20일 평균의 {v:.1f}배", "평소보다 많음" if v >= 1.3 else "평소보다 적음" if v <= 0.7 else "평소와 비슷"))
    return rows


def together(s):
    """기간별로 숫자 상태만 묶어 말함 - 방향 예측 없음."""
    if not s.get("ma50"):
        return ""
    short = [s["pb"] < 0.5, (s.get("rsi") or 50) < 50, s["close"] < s["ma50"]]
    n, below_long = sum(short), s["close"] < s["ma200"]
    sh = ("3개 모두 기준선 아래쪽" if n == 3 else "3개 모두 기준선 위쪽" if n == 0 else f"3개 중 {n}개가 기준선 아래쪽")
    lg = "아래" if below_long else "위"
    same = (n == 3 and below_long) or (n == 0 and not below_long)
    tail = ("짧은 지표와 긴 지표가 같은 쪽에 있어도 다음 움직임은 이 숫자들로 알 수 없습니다." if same else
            "기간이 짧은 지표와 긴 지표가 다른 쪽에 있는 일은 흔하며, 어느 쪽으로 움직일지는 이 숫자들로 알 수 없습니다.")
    return (f"짧은 기간 지표(%B·RSI·50일선)는 {sh}(기준선: 20일 평균·50·50일 평균)이고, "
            f"긴 기간 기준인 200일선보다 종가가 {lg}에 있습니다. {tail}")


def _ticks(lo, hi):
    """보기 좋은 둥근 눈금 3~4개."""
    raw = (hi - lo) / 4
    m = 10 ** len(str(int(raw))) / 10
    step = next(k * m for k in (1, 2, 2.5, 5, 10) if k * m >= raw)
    v = (int(lo / step) + 1) * step
    out = []
    while v < hi:
        out.append(v)
        v += step
    return out


def svg(chart, w=460, h=210):
    """밴드(면)·평균(점선)·종가(굵은 선). 세로 눈금 3개, 가로는 달 머리."""
    ys = [v for r in chart for v in (r[1], r[3], r[4])]
    lo, hi = min(ys), max(ys)
    pad = (hi - lo) * 0.06
    lo, hi = lo - pad, hi + pad
    L, R, T, B = 44, 6, 8, 22
    X = lambda i: L + (w - L - R) * i / (len(chart) - 1)
    Y = lambda v: T + (h - T - B) * (1 - (v - lo) / (hi - lo))
    pts = lambda k: " ".join(f"{X(i):.1f},{Y(r[k]):.1f}" for i, r in enumerate(chart))
    band = pts(3) + " " + " ".join(f"{X(i):.1f},{Y(r[4]):.1f}" for i, r in reversed(list(enumerate(chart))))
    ticks = "".join(f'<line x1="{L}" x2="{w - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="obb-grid"/>'
                    f'<text x="{L - 6}" y="{Y(v) + 4:.1f}" text-anchor="end" class="obb-ax">{_n(v)}</text>'
                    for v in _ticks(lo, hi))
    months, seen = [], set()
    for i, r in enumerate(chart):
        ym = r[0][:7]
        if ym not in seen and r[0][8:] <= "07" and i > 3:
            seen.add(ym)
            months.append(f'<text x="{X(i):.1f}" y="{h - 6}" text-anchor="middle" class="obb-ax">{int(ym[5:])}월</text>')
    i0 = len(chart) - 1
    return (f'<svg viewBox="0 0 {w} {h}" class="obb-svg" role="img" aria-label="최근 6개월 종가와 볼린저밴드">'
            f'{ticks}<polygon points="{band}" class="obb-band"/><polyline points="{pts(2)}" class="obb-mid"/>'
            f'<polyline points="{pts(1)}" class="obb-close"/><circle cx="{X(i0):.1f}" cy="{Y(chart[-1][1]):.1f}" r="4" class="obb-dot"/>'
            + "".join(months) + "</svg>")


CSS = """<style>
.obb{margin:34px 0 0}
.obb-h{font-family:var(--o-sub,inherit);font-size:20px;font-weight:800;margin:0 0 6px}
.obb-lead{font-size:14.5px;line-height:1.75;color:var(--o-ink-2);margin:0 0 16px}
.obb-grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:20px}
.obb-card{background:var(--o-card);border:2px solid var(--o-ink);box-shadow:6px 6px 0 var(--o-ink)}
.obb-head{display:flex;justify-content:space-between;align-items:center;background:var(--o-navy);color:var(--o-card);padding:8px 12px;font-weight:700}
.obb-head span{font-family:var(--o-px,monospace);font-size:11px;letter-spacing:.12em;font-weight:400}
.obb-body{padding:12px 14px 14px}
.obb-svg{width:100%;height:auto;display:block}
.obb-band{fill:var(--o-cold);opacity:.13}
.obb-mid{fill:none;stroke:var(--o-ink-2);stroke-width:1.2;stroke-dasharray:4 3}
.obb-close{fill:none;stroke:var(--o-ink);stroke-width:2}
.obb-dot{fill:var(--o-hot);stroke:var(--o-ink);stroke-width:1.5}
.obb-grid{stroke:var(--o-line);stroke-width:1}
.obb-ax{font-size:11px;fill:var(--o-ink-3)}
.obb-key{font-size:12px;color:var(--o-ink-2);margin:4px 0 10px}
.obb-key i{display:inline-block;width:14px;height:9px;margin:0 4px 0 10px;vertical-align:0}
.obb-tbl{width:100%;border-collapse:collapse;font-size:13.5px;font-variant-numeric:tabular-nums;margin:0 0 10px}
.obb-tbl td{padding:5px 2px;border-bottom:1px dashed var(--o-line)}
.obb-tbl td:last-child{text-align:right;font-weight:700}
.obb-now{font-size:14.5px;line-height:1.75;margin:0;padding-left:18px}
.obb-now li{margin:0 0 4px}
.obb-h3{font-size:15px;font-weight:800;margin:16px 0 6px}
.obb-oth td{vertical-align:top}
.obb-oth td:nth-child(2){text-align:right;white-space:nowrap;padding-right:10px}
.obb-oth td:last-child{text-align:left;font-weight:400;color:var(--o-ink-2)}
.obb-tog{font-size:14px;line-height:1.7;margin:8px 0 0;padding:8px 10px;background:var(--o-paper);border-left:3px solid var(--o-navy-3)}
.obb-how{font-size:13.5px;line-height:1.75;color:var(--o-ink-2);margin:16px 0 0}
</style>"""


def section(data):
    cards = []
    for t, name, key in TICKERS:
        s = data.get(key)
        if not s:
            continue
        rows = [("종가", _n(s["close"])), ("20일 평균", _n(s["mid"])), ("상단(평균+2σ)", _n(s["up"])), ("하단(평균−2σ)", _n(s["lo"])),
                ("%B", f"{s['pb']:.2f}"), ("밴드 폭", f"{s['width']:.1f}% · {s['width_rank']}번째 백분위")]
        cards.append(
            f'<div class="obb-card"><div class="obb-head">{name}<span>{s["date"].replace("-", ".")}</span></div><div class="obb-body">'
            + svg(s["chart"])
            + '<p class="obb-key"><i style="background:#18202c;height:3px"></i>종가<i style="border-top:2px dashed #4a5568;height:0"></i>20일 평균'
              '<i style="background:#3d6dff;opacity:.25"></i>밴드(±2σ)</p>'
            + '<table class="obb-tbl">' + "".join(f"<tr><td>{a}</td><td>{b}</td></tr>" for a, b in rows) + "</table>"
            + '<ul class="obb-now">' + "".join(f"<li>{x}</li>" for x in sentences(name, s)) + "</ul>"
            + ('<h3 class="obb-h3">함께 보는 지표</h3><table class="obb-tbl obb-oth">'
               + "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in others(s)) + "</table>"
               + (f'<p class="obb-tog">{together(s)}</p>' if together(s) else "") if others(s) else "")
            + "</div></div>")
    how = ('<p class="obb-how"><b>읽는 법·한계</b> 볼린저밴드는 최근 20거래일 종가의 평균을 가운데 선으로, 그 위아래 2표준편차를 띠로 그린 것입니다. '
           '%B는 종가가 띠의 어디에 있는지를 0(하단)~1(상단)로 나타내며, 0보다 작거나 1보다 크면 띠 밖입니다. '
           '띠 밖에서 마감했다는 것은 최근 20일에 비해 움직임이 컸다는 사실일 뿐, 다음 움직임의 방향을 알려 주지 않습니다. '
           '밴드 폭 백분위는 최근 약 5년 동안 매일 잰 폭 가운데 오늘 폭보다 좁거나 같은 날의 비율입니다. 지수는 배당을 뺀 가격(Yahoo Finance 종가)입니다.</p>'
           '<p class="obb-how"><b>함께 보는 지표</b> RSI(14일)는 최근 14거래일 동안 오른 폭이 오르내린 폭 전체에서 차지하는 비율을 0~100으로 나타낸 값(와일더 방식)으로, '
           '70 이상을 과열, 30 이하를 침체라 부르는 관례가 있지만 그 구간에 오래 머무는 경우도 많습니다. '
           '이동평균은 최근 50일·200일 종가의 단순 평균이고, 50일선이 200일선 위에 있으면 정배열, 아래면 역배열이라 부릅니다. '
           '거래량은 전 거래일 거래량을 그 앞 20거래일 평균과 견준 배수입니다. 볼린저밴드를 만든 존 볼린저도 밴드만 보지 말고 성격이 다른 지표(거래량·모멘텀 등)와 함께 보라고 권했습니다. '
           '어느 지표도 다음 움직임을 알려 주지 않으며, 이 칸은 매수·매도 권유가 아닙니다.</p>')
    return (CSS + '<section class="obb"><h2 class="obb-h">볼린저밴드로 본 지금: S&amp;P 500·코스피</h2>'
            '<p class="obb-lead">최근 20거래일 평균과 변동 폭으로 그린 띠 안에서 오늘 종가가 어디쯤인지 봅니다. 매일 아침 전날 종가로 다시 계산합니다.</p>'
            '<div class="obb-grid2">' + "".join(cards) + "</div>" + how + "</section>")


def rsi(vals, n=14):
    """와일더 방식 RSI(14일). 상승폭 평균 / (상승+하락폭 평균) × 100."""
    if len(vals) < n + 1:
        return None
    ch = [b - a for a, b in zip(vals, vals[1:])]
    up = sum(max(c, 0) for c in ch[:n]) / n
    dn = sum(max(-c, 0) for c in ch[:n]) / n
    for c in ch[n:]:
        up = (up * (n - 1) + max(c, 0)) / n
        dn = (dn * (n - 1) + max(-c, 0)) / n
    return 100.0 if dn == 0 else round(100 - 100 / (1 + up / dn), 1)


def extras(closes, vols):
    """RSI·50/200일 이동평균·거래량(전날 거래량 ÷ 20일 평균). 거래량이 0이거나 없으면 뺌."""
    v = [x for _, x in closes]
    ma50, ma200 = sum(v[-50:]) / 50, sum(v[-200:]) / 200
    out = {"rsi": rsi(v), "ma50": round(ma50, 2), "ma200": round(ma200, 2),
           "ma50_prev": round(sum(v[-70:-20]) / 50, 2), "ma200_prev": round(sum(v[-220:-20]) / 200, 2)}
    vv = [x for x in vols[-21:] if x and x > 0]
    if len(vv) == 21:
        out["vol_ratio"] = round(vv[-1] / (sum(vv[:-1]) / 20), 2)
    return out


def collect():
    import yfinance as yf
    data = {}
    for t, name, key in TICKERS:
        h = yf.Ticker(t).history(period="6y")
        h = h[h["Close"].notna()]
        closes = [(f"{i:%Y-%m-%d}", float(v)) for i, v in h["Close"].items()]
        data[key] = stats(closes)
        if data[key]:
            data[key].update(extras(closes, [float(x) for x in h["Volume"].fillna(0)]))
            print(f"[boll] {key} 거래량 최근 5일", [int(x) for x in h["Volume"].fillna(0)[-5:]])
    return data


def main(mode="preview"):
    p = os.path.join(ROOT, "lab", "boll.json")
    data = json.load(open(p, encoding="utf-8")) if mode == "local" else collect()
    if mode != "local":
        json.dump(data, open(p, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    if mode == "preview":
        print("[boll-json]", json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    h = section(data)
    open(os.path.join(ROOT, "lab", "boll.html"), "w", encoding="utf-8").write(h)
    for k, s in data.items():
        if s:
            print(f"[boll] {k} {s['date']} 종가 {s['close']} 평균 {s['mid']} %B {s['pb']} 폭 {s['width']}% ({s['width_rank']}백분위) "
                  f"밖 연속 {s['side']} {s['streak']}일 | 20일 중 아래 {s['below20']} 위 {s['above20']}")
            print("[boll]  ", " / ".join(sentences(k, s)))
    return 0


if __name__ == "__main__":
    sys.exit(main(*(sys.argv[1:2] or ["preview"])))
