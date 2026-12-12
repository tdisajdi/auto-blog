"""온도판 '볼린저밴드로 본 지금' 칸 (12-11 사용자 제안 'S&P 500·코스피 볼린저밴드 + 현 상황 설명', 같은 날 '일·주·월로 나눠 보기').
- 계산: 20봉 평균 ± 2 표준편차(모집단). %B = (종가 - 하단) / (상단 - 하단). 밴드 폭 = (상단 - 하단) / 평균.
- 일봉·주봉·월봉 세 가지(탭). 주봉·월봉의 마지막 봉은 아직 끝나지 않은 이번 주·이번 달(가장 최근 종가까지).
  년봉은 뺌: 20봉 = 20년 평균이라 거의 쓰지 않고, 코스피는 자료(1996~)로 그릴 수 있는 점이 10개 남짓.
- 함께 보는 지표: RSI(14봉, 와일더), 이동평균(일·주 50/200, 월 12/60), 거래량(직전 완성 봉 ÷ 앞 20봉 평균).
- 설명 문장은 숫자를 말로 옮긴 것만(오른다/내린다·사라/팔라 같은 예측·판단 없음 - DECISIONS 11-11 온도판 원칙).
- 그래프는 서버에서 그린 SVG, 탭은 CSS만(스크립트 없음 - 12-11 워드프레스 & 바꿈 문제와 무관, 검색도 읽음).
실행: python site_pages/upload.py boll(-local)  → lab/boll.json, lab/boll.html"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TICKERS = [("^GSPC", "S&P 500", "spx"), ("^KS11", "코스피", "kospi")]
N, K = 20, 2.0
# 기호, 탭 이름, 봉 단위(문장용), 그래프에 보일 봉 수, 이동평균 두 개, 밴드 폭 비교 봉 수, 1년 봉 수
TF = [("d", "일봉", "거래일", 126, (50, 200), 1260, 252),
      ("w", "주봉", "주", 104, (50, 200), 520, 52),
      ("m", "월봉", "개월", 120, (12, 60), 360, 12)]
TFD = {t[0]: t for t in TF}


def bands(closes):
    """closes: [(날짜, 종가)] 날짜순 → [(날짜, 종가, 평균, 상단, 하단)] (앞 19봉은 평균 없음 → 뺌)."""
    out = []
    for i in range(N - 1, len(closes)):
        w = [v for _, v in closes[i - N + 1:i + 1]]
        m = sum(w) / N
        sd = (sum((v - m) ** 2 for v in w) / N) ** 0.5
        out.append((closes[i][0], closes[i][1], m, m + K * sd, m - K * sd))
    return out


def rsi(vals, n=14):
    """와일더 방식 RSI(14봉). 상승폭 평균 / (상승+하락폭 평균) × 100."""
    if len(vals) < n + 1:
        return None
    ch = [b - a for a, b in zip(vals, vals[1:])]
    up = sum(max(c, 0) for c in ch[:n]) / n
    dn = sum(max(-c, 0) for c in ch[:n]) / n
    for c in ch[n:]:
        up = (up * (n - 1) + max(c, 0)) / n
        dn = (dn * (n - 1) + max(-c, 0)) / n
    return 100.0 if dn == 0 else round(100 - 100 / (1 + up / dn), 1)


def stats(closes, vols=None, tf="d"):
    _, _, _, show, (ma_a, ma_b), wwin, per_year = TFD[tf]
    b = bands(closes)
    if len(b) < 60 or len(closes) < ma_b + 20:
        return None
    d, c, m, up, lo = b[-1]
    pb = (c - lo) / (up - lo) if up > lo else 0.5
    widths = [(u - l) / mm * 100 for _, _, mm, u, l in b[-wwin:]]
    wd = widths[-1]
    rank = round(sum(1 for x in widths if x <= wd) / len(widths) * 100)
    last20 = b[-20:]
    streak, side = 0, None                      # 지금까지 몇 봉 연속 밴드 밖/안
    for _, cc, _, uu, ll in reversed(b):
        s = "below" if cc < ll else "above" if cc > uu else "in"
        if side is None:
            side = s
        if s != side:
            break
        streak += 1
    v = [x for _, x in closes]
    out = {"date": d, "close": round(c, 2), "mid": round(m, 2), "up": round(up, 2), "lo": round(lo, 2),
           "pb": round(pb, 2), "width": round(wd, 1), "width_rank": rank,
           "below20": sum(1 for _, cc, _, _, ll in last20 if cc < ll), "above20": sum(1 for _, cc, _, uu, _ in last20 if cc > uu),
           "side": side, "streak": streak, "years": round(len(widths) / per_year, 1), "rsi": rsi(v),
           "ma_a": round(sum(v[-ma_a:]) / ma_a, 2), "ma_b": round(sum(v[-ma_b:]) / ma_b, 2),
           "ma_a_prev": round(sum(v[-ma_a - 4:-4]) / ma_a, 2), "ma_b_prev": round(sum(v[-ma_b - 4:-4]) / ma_b, 2),
           "chart": [(x[0], round(x[1], 2), round(x[2], 2), round(x[3], 2), round(x[4], 2)) for x in b[-show:]]}
    if vols:
        # 일봉은 마지막 날, 주·월봉은 아직 안 끝난 마지막 봉을 빼고 직전 완성 봉을 앞 20봉과 비교
        vv = vols[-21:] if tf == "d" else vols[-22:-1]
        if len(vv) == 21 and all(x and x > 0 for x in vv):
            out["vol_ratio"] = round(vv[-1] / (sum(vv[:-1]) / 20), 2)
    return out


def _n(v):
    return f"{v:,.0f}" if v >= 1000 else f"{v:,.2f}"


def sentences(name, s, tf="d"):
    """숫자를 말로만 - 예측·판단 낱말 없음."""
    u = TFD[tf][2]
    gap = (s["close"] / s["mid"] - 1) * 100
    where = ("밴드 아래쪽 바깥(하단보다 낮음)" if s["pb"] < 0 else "밴드 위쪽 바깥(상단보다 높음)" if s["pb"] > 1 else
             "밴드 안 아래쪽" if s["pb"] < 0.35 else "밴드 안 위쪽" if s["pb"] > 0.65 else "밴드 안 가운데쯤")
    out = [f"{name} 종가({_n(s['close'])})는 20{u} 평균({_n(s['mid'])})보다 {abs(gap):.1f}% {'아래' if gap < 0 else '위'}입니다. "
           f"%B {s['pb']:.2f}, {where}입니다."]
    wide = ("넓은 편" if s["width_rank"] >= 70 else "좁은 편" if s["width_rank"] <= 30 else "중간쯤")
    out.append(f"밴드 폭은 평균의 {s['width']:.1f}%이고, 최근 {s['years']:g}년 중 {s['width_rank']}번째 백분위({wide})입니다. "
               f"폭이 넓을수록 최근 20{u} 등락이 컸다는 뜻입니다.")
    if s["side"] != "in":
        out.append(f"{s['streak']}{'봉' if tf != 'd' else '거래일'} 연속 밴드 {'아래' if s['side'] == 'below' else '위'} 바깥에서 마감했습니다.")
    out.append(f"최근 20{'봉' if tf != 'd' else '거래일'} 가운데 하단 아래 마감 {s['below20']}번, 상단 위 마감 {s['above20']}번.")
    return out


def others(s, tf="d"):
    """함께 보는 지표: (이름, 지금 값, 흔히 쓰는 기준으로 본 지금 위치). 기준은 관례를 옮긴 것이지 신호가 아님."""
    _, _, u, _, (ma_a, ma_b), _, _ = TFD[tf]
    rows, c = [], s["close"]
    uu = "일" if tf == "d" else u
    if s.get("rsi") is not None:
        r = s["rsi"]
        pos = ("70 이상('과열'이라 부르는 구간)" if r >= 70 else "30 이하('침체'라 부르는 구간)" if r <= 30 else
               "30~70 사이(보통 구간), 50보다 아래" if r < 50 else "30~70 사이(보통 구간), 50보다 위")
        rows.append((f"RSI(14{uu})", f"{r:.0f}", pos))
    for k, n in (("ma_a", ma_a), ("ma_b", ma_b)):
        g = (c / s[k] - 1) * 100
        trend = f"4{'거래일' if tf == 'd' else u} 전보다 " + ("올라감" if s[k] > s[k + "_prev"] else "내려감")
        rows.append((f"{n}{uu} 이동평균", _n(s[k]), f"종가가 {abs(g):.1f}% {'위' if g >= 0 else '아래'} · 평균선은 {trend}"))
    rows.append((f"{ma_a}{uu}선과 {ma_b}{uu}선", "정배열" if s["ma_a"] > s["ma_b"] else "역배열",
                 f"{ma_a}{uu}선이 {ma_b}{uu}선보다 " + ("위" if s["ma_a"] > s["ma_b"] else "아래")))
    if s.get("vol_ratio"):
        v = s["vol_ratio"]
        what = "전 거래일" if tf == "d" else ("지난주" if tf == "w" else "지난달")
        rows.append(("거래량", f"{v:.1f}배", f"{what} 거래량 ÷ 앞 20{'거래일' if tf == 'd' else u} 평균 · "
                     + ("평소보다 많음" if v >= 1.3 else "평소보다 적음" if v <= 0.7 else "평소와 비슷")))
    return rows


def together(s, tf="d"):
    """기간별로 숫자 상태만 묶어 말함 - 방향 예측 없음."""
    _, _, u, _, (ma_a, ma_b), _, _ = TFD[tf]
    uu = "일" if tf == "d" else u
    short = [s["pb"] < 0.5, (s.get("rsi") or 50) < 50, s["close"] < s["ma_a"]]
    n, below_long = sum(short), s["close"] < s["ma_b"]
    sh = ("3개 모두 기준선 아래쪽" if n == 3 else "3개 모두 기준선 위쪽" if n == 0 else f"3개 중 {n}개가 기준선 아래쪽")
    same = (n == 3 and below_long) or (n == 0 and not below_long)
    tail = ("짧은 지표와 긴 지표가 같은 쪽에 있어도 다음 움직임은 이 숫자들로 알 수 없습니다." if same else
            "기간이 짧은 지표와 긴 지표가 다른 쪽에 있는 일은 흔하며, 어느 쪽으로 움직일지는 이 숫자들로 알 수 없습니다.")
    return (f"짧은 지표(%B·RSI·{ma_a}{uu}선)는 {sh}(기준선: 20{uu} 평균·50·{ma_a}{uu} 평균)이고, "
            f"긴 기준인 {ma_b}{uu}선보다 종가가 {'아래' if below_long else '위'}에 있습니다. {tail}")


# 영어판(ondo-board-en) - 같은 숫자, 같은 원칙(사실만)
UNIT_EN = {"d": ("day", "days", "daily"), "w": ("week", "weeks", "weekly"), "m": ("month", "months", "monthly")}
TAB_EN = {"d": "Daily", "w": "Weekly", "m": "Monthly"}


def _ord(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def sentences_en(name, s, tf="d"):
    one, many, _ = UNIT_EN[tf]
    gap = (s["close"] / s["mid"] - 1) * 100
    where = ("outside the band, below the lower line" if s["pb"] < 0 else "outside the band, above the upper line" if s["pb"] > 1 else
             "inside the band, lower part" if s["pb"] < 0.35 else "inside the band, upper part" if s["pb"] > 0.65 else "inside the band, around the middle")
    out = [f"The {name} close ({_n(s['close'])}) is {abs(gap):.1f}% {'below' if gap < 0 else 'above'} its 20-{one} average ({_n(s['mid'])}). "
           f"%B is {s['pb']:.2f}: {where}."]
    wide = "wide" if s["width_rank"] >= 70 else "narrow" if s["width_rank"] <= 30 else "middling"
    out.append(f"The band is {s['width']:.1f}% of the average wide, the {_ord(s['width_rank'])} percentile of the past {s['years']:g} years ({wide}). "
               f"A wider band means bigger swings over the last 20 {many}.")
    if s["side"] != "in":
        out.append(f"It has closed {'below' if s['side'] == 'below' else 'above'} the band for {s['streak']} {many if s['streak'] > 1 else one} in a row.")
    out.append(f"Of the last 20 {many}: {s['below20']} closed below the lower line, {s['above20']} above the upper line.")
    return out


def others_en(s, tf="d"):
    one, many, _ = UNIT_EN[tf]
    ma_a, ma_b = TFD[tf][4]
    rows, c = [], s["close"]
    if s.get("rsi") is not None:
        r = s["rsi"]
        pos = ("70 or above (the zone called 'overbought')" if r >= 70 else "30 or below (the zone called 'oversold')" if r <= 30 else
               "between 30 and 70 (normal zone), below 50" if r < 50 else "between 30 and 70 (normal zone), above 50")
        rows.append((f"RSI (14 {many})", f"{r:.0f}", pos))
    for k, n in (("ma_a", ma_a), ("ma_b", ma_b)):
        g = (c / s[k] - 1) * 100
        rows.append((f"{n}-{one} moving average", _n(s[k]),
                     f"close is {abs(g):.1f}% {'above' if g >= 0 else 'below'} · the average is {'higher' if s[k] > s[k + '_prev'] else 'lower'} than 4 {many} ago"))
    up = s["ma_a"] > s["ma_b"]
    rows.append((f"{ma_a}- vs {ma_b}-{one} line", "short above" if up else "short below",
                 f"the {ma_a}-{one} line is {'above' if up else 'below'} the {ma_b}-{one} line"))
    if s.get("vol_ratio"):
        v = s["vol_ratio"]
        what = "Previous day's" if tf == "d" else ("Last week's" if tf == "w" else "Last month's")
        rows.append(("Volume", f"{v:.1f}x", f"{what} volume ÷ average of the 20 before · "
                     + ("above usual" if v >= 1.3 else "below usual" if v <= 0.7 else "about usual")))
    return rows


def together_en(s, tf="d"):
    one, many, _ = UNIT_EN[tf]
    ma_a, ma_b = TFD[tf][4]
    short = [s["pb"] < 0.5, (s.get("rsi") or 50) < 50, s["close"] < s["ma_a"]]
    n, below_long = sum(short), s["close"] < s["ma_b"]
    sh = "all 3 are below their midlines" if n == 3 else "all 3 are above their midlines" if n == 0 else f"{n} of 3 are below their midlines"
    same = (n == 3 and below_long) or (n == 0 and not below_long)
    tail = ("Even when short and long measures sit on the same side, these numbers do not tell the next move." if same else
            "Short and long measures often sit on different sides, and these numbers do not tell which way it will move next.")
    return (f"Shorter measures (%B, RSI, {ma_a}-{one} line): {sh} (midlines: 20-{one} average, 50, {ma_a}-{one} average). "
            f"The close is {'below' if below_long else 'above'} the longer {ma_b}-{one} line. {tail}")


def _ticks(lo, hi):
    """보기 좋은 둥근 눈금 2~4개."""
    raw = (hi - lo) / 4
    m = 10 ** len(str(int(raw))) / 10
    step = next(k * m for k in (1, 2, 2.5, 5, 10) if k * m >= raw)
    v = (int(lo / step) + 1) * step
    out = []
    while v < hi:
        out.append(v)
        v += step
    return out


MON_EN = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def _xlabel(prev, cur, tf, lang="ko"):
    """가로 눈금: 일봉 달마다 'N월', 주봉 분기마다 'YY.M', 월봉 2년마다 'YYYY'."""
    if prev is None:
        return None
    if tf == "d":
        return (MON_EN[int(cur[5:7]) - 1] if lang == "en" else f"{int(cur[5:7])}월") if cur[:7] != prev[:7] else None
    if tf == "w":
        return (f"{MON_EN[int(cur[5:7]) - 1]} '{cur[2:4]}" if lang == "en" else f"{cur[2:4]}.{int(cur[5:7])}") if cur[:7] != prev[:7] and int(cur[5:7]) in (1, 4, 7, 10) else None
    return cur[:4] if cur[:4] != prev[:4] and int(cur[:4]) % 2 == 0 else None


def svg(chart, tf="d", w=460, h=210, lang="ko"):
    """밴드(면)·평균(점선)·종가(굵은 선). 세로 둥근 눈금, 가로는 기간 머리."""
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
    xs = []
    for i, r in enumerate(chart):
        lab = _xlabel(chart[i - 1][0] if i else None, r[0], tf, lang)
        if lab and 12 < X(i) < w - 14:
            xs.append(f'<text x="{X(i):.1f}" y="{h - 6}" text-anchor="middle" class="obb-ax">{lab}</text>')
    i0 = len(chart) - 1
    aria = TAB_EN[tf] + " closes and Bollinger Bands" if lang == "en" else TFD[tf][1] + " 종가와 볼린저밴드"
    return (f'<svg viewBox="0 0 {w} {h}" class="obb-svg" role="img" aria-label="{aria}">'
            f'{ticks}<polygon points="{band}" class="obb-band"/><polyline points="{pts(2)}" class="obb-mid"/>'
            f'<polyline points="{pts(1)}" class="obb-close"/><circle cx="{X(i0):.1f}" cy="{Y(chart[-1][1]):.1f}" r="4" class="obb-dot"/>'
            + "".join(xs) + "</svg>")


CSS = """<style>
.obb{margin:34px 0 0}
.obb-h{font-family:var(--o-sub,inherit);font-size:20px;font-weight:800;margin:0 0 6px}
.obb-lead{font-size:14.5px;line-height:1.75;color:var(--o-ink-2);margin:0 0 16px}
.obb-grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:20px}
.obb-card{background:var(--o-card);border:2px solid var(--o-ink);box-shadow:6px 6px 0 var(--o-ink)}
.obb-head{display:flex;justify-content:space-between;align-items:center;background:var(--o-navy);color:var(--o-card);padding:8px 12px;font-weight:700}
.obb-head span{font-family:var(--o-px,monospace);font-size:11px;letter-spacing:.12em;font-weight:400}
.obb-body{padding:12px 14px 14px;position:relative}
.obb-body>input{position:absolute;opacity:0;pointer-events:none}
.obb-tabs{display:flex;margin:0 0 10px;border:2px solid var(--o-ink)}
.obb-tabs label{flex:1;text-align:center;padding:7px 0;font-size:14px;font-weight:700;cursor:pointer;color:var(--o-ink-2);background:var(--o-card)}
.obb-tabs label+label{border-left:2px solid var(--o-ink)}
.obb-p{display:none}
.obb-body>input:nth-of-type(1):checked~.obb-p-d,.obb-body>input:nth-of-type(2):checked~.obb-p-w,.obb-body>input:nth-of-type(3):checked~.obb-p-m{display:block}
.obb-body>input:nth-of-type(1):checked~.obb-tabs label:nth-child(1),.obb-body>input:nth-of-type(2):checked~.obb-tabs label:nth-child(2),.obb-body>input:nth-of-type(3):checked~.obb-tabs label:nth-child(3){background:var(--o-navy);color:var(--o-card)}
.obb-body>input:focus-visible~.obb-tabs{outline:3px solid var(--o-cold);outline-offset:2px}
.obb-svg{width:100%;height:auto;display:block}
.obb-band{fill:var(--o-cold);opacity:.13}
.obb-mid{fill:none;stroke:var(--o-ink-2);stroke-width:1.2;stroke-dasharray:4 3}
.obb-close{fill:none;stroke:var(--o-ink);stroke-width:2}
.obb-dot{fill:var(--o-hot);stroke:var(--o-ink);stroke-width:1.5}
.obb-grid{stroke:var(--o-line);stroke-width:1}
.obb-ax{font-size:11px;fill:var(--o-ink-3)}
.obb-key{font-size:12px;color:var(--o-ink-2);margin:4px 0 10px}
.obb-key i{display:inline-block;width:14px;height:9px;margin:0 4px 0 10px;vertical-align:0}
.obb-key .obb-k1{background:var(--o-ink);height:3px}
.obb-key .obb-k2{border-top:2px dashed var(--o-ink-2);height:0}
.obb-key .obb-k3{background:var(--o-cold);opacity:.25}
.obb-tbl{width:100%;border-collapse:collapse;font-size:13.5px;font-variant-numeric:tabular-nums;margin:0 0 10px}
.obb-tbl td{padding:5px 2px;border-bottom:1px dashed var(--o-line);vertical-align:top}
.obb-tbl td:last-child{text-align:right;font-weight:700;white-space:nowrap;padding-left:8px}
.obb-tbl small{display:block;font-size:12.5px;color:var(--o-ink-2);line-height:1.5;margin-top:1px}
.obb-now{font-size:14.5px;line-height:1.75;margin:0;padding-left:18px}
.obb-now li{margin:0 0 4px}
.obb-h3{font-size:15px;font-weight:800;margin:16px 0 6px}
.obb-tog{font-size:14px;line-height:1.7;margin:8px 0 0;padding:8px 10px;background:var(--o-paper);border-left:3px solid var(--o-navy-3)}
.obb-how{font-size:13.5px;line-height:1.75;color:var(--o-ink-2);margin:16px 0 0}
</style>"""


def panel(name, s, tf, lang="ko"):
    en = lang == "en"
    one = UNIT_EN[tf][0]
    if en:
        rows = [("Close", _n(s["close"])), (f"20-{one} average", _n(s["mid"])), ("Upper (avg + 2σ)", _n(s["up"])),
                ("Lower (avg − 2σ)", _n(s["lo"])), ("%B", f"{s['pb']:.2f}"), ("Band width", f"{s['width']:.1f}% · {_ord(s['width_rank'])} pct")]
        sent, oth, tog = sentences_en(name, s, tf), others_en(s, tf), together_en(s, tf)
        key = '<i class="obb-k1"></i>Close<i class="obb-k2"></i>20-bar average<i class="obb-k3"></i>Band (±2σ)'
        h3 = "Other indicators people check"
    else:
        rows = [("종가", _n(s["close"])), (f"20{'일' if tf == 'd' else TFD[tf][2]} 평균", _n(s["mid"])),
                ("상단(평균+2σ)", _n(s["up"])), ("하단(평균−2σ)", _n(s["lo"])),
                ("%B", f"{s['pb']:.2f}"), ("밴드 폭", f"{s['width']:.1f}% · {s['width_rank']}번째 백분위")]
        sent, oth, tog = sentences(name, s, tf), others(s, tf), together(s, tf)
        key = '<i class="obb-k1"></i>종가<i class="obb-k2"></i>20봉 평균<i class="obb-k3"></i>밴드(±2σ)'
        h3 = "함께 보는 지표"
    return (f'<div class="obb-p obb-p-{tf}">' + svg(s["chart"], tf, lang=lang)
            + f'<p class="obb-key">{key}</p>'
            + '<table class="obb-tbl">' + "".join(f"<tr><td>{a}</td><td>{b}</td></tr>" for a, b in rows) + "</table>"
            + '<ul class="obb-now">' + "".join(f"<li>{x}</li>" for x in sent) + "</ul>"
            + f'<h3 class="obb-h3">{h3}</h3><table class="obb-tbl">'
            + "".join(f"<tr><td>{a}<small>{c}</small></td><td>{b}</td></tr>" for a, b, c in oth) + "</table>"
            + f'<p class="obb-tog">{tog}</p></div>')


HOW_KO = ('<p class="obb-how"><b>읽는 법·한계</b> 볼린저밴드는 최근 20봉(일봉이면 20거래일, 주봉이면 20주, 월봉이면 20개월) 종가의 평균을 가운데 선으로, '
          '그 위아래 2표준편차를 띠로 그린 것입니다. %B는 종가가 띠의 어디에 있는지를 0(하단)~1(상단)로 나타내며, 0보다 작거나 1보다 크면 띠 밖입니다. '
          '띠 밖에서 마감했다는 것은 그 기간에 비해 움직임이 컸다는 사실일 뿐, 다음 움직임의 방향을 알려 주지 않습니다. '
          '밴드 폭 백분위는 일봉 최근 약 5년, 주봉 약 10년, 월봉 최대 30년 동안 잰 폭 가운데 지금 폭보다 좁거나 같은 봉의 비율입니다. '
          '주봉·월봉의 마지막 봉은 아직 끝나지 않은 이번 주·이번 달이라 가장 최근 종가까지 반영합니다. '
          '지수는 배당을 뺀 가격(Yahoo Finance 종가)이고, 매일 아침 전 거래일 종가로 다시 계산합니다.</p>'
          '<p class="obb-how"><b>함께 보는 지표</b> RSI(14봉)는 최근 14봉 동안 오른 폭이 오르내린 폭 전체에서 차지하는 비율을 0~100으로 나타낸 값(와일더 방식)으로, '
          '70 이상을 과열, 30 이하를 침체라 부르는 관례가 있지만 그 구간에 오래 머무는 경우도 많습니다. '
          '이동평균은 종가의 단순 평균으로 일봉·주봉은 50·200봉, 월봉은 12·60개월(1년·5년)을 씁니다. 짧은 선이 긴 선 위에 있으면 정배열, 아래면 역배열이라 부릅니다. '
          '거래량은 일봉이면 전 거래일, 주봉·월봉이면 직전에 끝난 주·달의 거래량을 그 앞 20봉 평균과 견준 배수입니다. '
          '볼린저밴드를 만든 존 볼린저도 밴드만 보지 말고 성격이 다른 지표(거래량·모멘텀 등)와 함께 보라고 권했습니다. '
          '어느 지표도 다음 움직임을 알려 주지 않으며, 이 칸은 매수·매도 권유가 아닙니다.</p>')
HOW_EN = ('<p class="obb-how"><b>How to read it, and its limits</b> Bollinger Bands draw the average of the last 20 closes (20 trading days on the daily tab, 20 weeks on weekly, 20 months on monthly) '
          'as the middle line, with a band 2 standard deviations above and below. %B shows where the close sits in the band, from 0 (lower line) to 1 (upper line); below 0 or above 1 means outside the band. '
          'A close outside the band only says the move was large for that period; it does not tell the direction of the next move. '
          'The band-width percentile is the share of bars, over about the last 5 years (daily), 10 years (weekly) or up to 30 years (monthly), whose band was as narrow as or narrower than now. '
          'The last weekly and monthly bar is the current, unfinished week or month, up to the latest close. '
          'Indices are price-only, excluding dividends (Yahoo Finance closes), recalculated every morning (Korea time) with the previous close.</p>'
          '<p class="obb-how"><b>Other indicators</b> RSI (14 bars, Wilder method) is the share of gains in the total up-and-down moves over the last 14 bars, on a 0-100 scale. '
          'By convention 70 or above is called overbought and 30 or below oversold, but prices often stay in those zones for a long time. '
          'Moving averages are simple averages of closes: 50 and 200 bars on the daily and weekly tabs, 12 and 60 months (1 and 5 years) on monthly. '
          'Volume compares the previous day (daily) or the last finished week or month with the average of the 20 bars before it. '
          'John Bollinger, who created the bands, also advised reading them together with indicators of a different kind, such as volume or momentum. '
          'No indicator tells the next move, and this section is not a recommendation to buy or sell.</p>')


def section(data, lang="ko"):
    en = lang == "en"
    cards = []
    for t, name, key in TICKERS:
        d = data.get(key) or {}
        tfs = [x for x in TF if d.get(x[0])]
        if not tfs:
            continue
        nm = "KOSPI" if (en and key == "kospi") else name
        tab = (lambda x: TAB_EN[x[0]]) if en else (lambda x: x[1])
        radios = "".join(f'<input type="radio" name="obb-{key}" id="obb-{key}-{x[0]}" aria-label="{tab(x)}"{" checked" if i == 0 else ""}>'
                         for i, x in enumerate(tfs))
        labels = '<div class="obb-tabs">' + "".join(f'<label for="obb-{key}-{x[0]}">{tab(x)}</label>' for x in tfs) + "</div>"
        cards.append(f'<div class="obb-card"><div class="obb-head">{nm}<span>{d[tfs[0][0]]["date"].replace("-", ".")}</span></div>'
                     '<div class="obb-body">' + radios + labels + "".join(panel(nm, d[x[0]], x[0], lang) for x in tfs) + "</div></div>")
    if not cards:
        return ""
    if en:
        head = ('<h2 class="obb-h">Bollinger Bands now: S&amp;P 500 and KOSPI</h2>'
                '<p class="obb-lead">Where the latest close sits inside a band drawn from the average and the size of recent swings, on daily, weekly and monthly bars. '
                'Daily reflects the last few weeks, weekly the last few months, monthly the last few years.</p>')
    else:
        head = ('<h2 class="obb-h">볼린저밴드로 본 지금: S&amp;P 500·코스피</h2>'
                '<p class="obb-lead">평균과 변동 폭으로 그린 띠 안에서 지금 종가가 어디쯤인지 일봉·주봉·월봉으로 나눠 봅니다. '
                '일봉은 최근 몇 주, 주봉은 몇 달, 월봉은 몇 년의 흐름에 비춘 위치입니다.</p>')
    return (CSS + '<section class="obb">' + head + '<div class="obb-grid2">' + "".join(cards) + "</div>"
            + (HOW_EN if en else HOW_KO) + "</section>")


def resample(daily, vols, tf):
    """일봉 → 주봉(ISO 주)·월봉. 각 봉 종가 = 그 기간 마지막 종가, 거래량 = 합. 날짜는 그 기간 마지막 거래일."""
    if tf == "d":
        return daily, vols
    import datetime
    key = (lambda d: datetime.date.fromisoformat(d).isocalendar()[:2]) if tf == "w" else (lambda d: d[:7])
    out, ov = [], []
    for (d, c), v in zip(daily, vols):
        k = key(d)
        if out and out[-1][0] == k:
            out[-1] = (k, d, c)
            ov[-1] += v
        else:
            out.append((k, d, c))
            ov.append(v)
    return [(d, c) for _, d, c in out], ov


NAVER_CHART = ("https://m.stock.naver.com/front-api/external/chart/domestic/info"
               "?symbol={sym}&requestType=1&startTime={a}&endTime={b}&timeframe=day")
NAVER_SYM = {"^KS11": "KOSPI"}


def naver_days(sym, days=40):
    """네이버 일봉 [(YYYY-MM-DD, 종가, 거래량)] - 실패하면 []. 응답이 따옴표 섞인 표 글자라 숫자 줄만 골라 읽는다."""
    import datetime as dt
    import re
    import requests
    b = dt.date.today() + dt.timedelta(days=1)
    a = b - dt.timedelta(days=days)
    try:
        r = requests.get(NAVER_CHART.format(sym=sym, a=f"{a:%Y%m%d}", b=f"{b:%Y%m%d}"), timeout=(8, 20),
                         headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"})
        if r.status_code != 200:
            return []
        out = []
        for m in re.finditer(r'\["(\d{8})",\s*([\d.]+),\s*([\d.]+),\s*([\d.]+),\s*([\d.]+),\s*([\d.]+)', r.text):
            d = m.group(1)
            out.append((f"{d[:4]}-{d[4:6]}-{d[6:]}", float(m.group(5)), float(m.group(6))))
        return out
    except Exception as e:
        print(f"[boll] 네이버 일봉 못 받음({type(e).__name__})")
        return []


def fill_recent(t, h):
    """12-12: 야후 긴 기간 자료에서 마지막 거래일이 빠지는 날이 있다(코스피 12-11 - max·1mo 둘 다 없음 실제 확인).
    ① 최근 1달로 덮어 보충 ② 코스피는 그래도 빠진 날을 네이버 일봉으로 이어 붙임(거래량은 겹치는 날의 비율로 단위를 맞춤)."""
    import pandas as pd
    import yfinance as yf
    try:
        r = yf.Ticker(t).history(period="1mo")
        if r is not None and len(r):
            h = pd.concat([h, r])
            h = h[~h.index.normalize().duplicated(keep="last")].sort_index()
    except Exception as e:
        print(f"[boll] {t} 최근 1달 보충 건너뜀({type(e).__name__})")
    if h is None or not len(h):
        return h
    h = h[h["Close"].notna()]   # 야후가 날짜만 있고 종가가 빈 줄을 줄 때가 있음 - 그날을 '있음'으로 보면 보충이 안 됨
    if t not in NAVER_SYM:
        return h
    try:
        return _naver_fill(h, NAVER_SYM[t], t)
    except Exception as e:      # 보충이 깨져도 야후 자료는 그대로
        print(f"[boll] {t} 네이버 보충 실패({type(e).__name__}) - 야후 자료만")
        return h


def _naver_fill(h, sym, t):
    import pandas as pd
    nv = naver_days(sym)
    have = {f"{i:%Y-%m-%d}": i for i in h.index}
    last = max(have)
    ratios = [float(h.loc[have[d], "Volume"]) / v for d, _, v in nv if d in have and v > 0 and h.loc[have[d], "Volume"] > 0]
    ratio = sorted(ratios)[len(ratios) // 2] if ratios else 0.0
    new = [(d, c, v) for d, c, v in nv if d > last]
    print(f"[boll] {t} 네이버 일봉 {len(nv)}개(마지막 {nv[-1][0] if nv else '-'}) · 야후 마지막 {last}")
    if not new:
        return h
    tz = h.index.tz
    idx = pd.DatetimeIndex([pd.Timestamp(d, tz=tz) for d, _, _ in new])
    add = pd.DataFrame({"Close": [c for _, c, _ in new], "Volume": [v * ratio for _, _, v in new]}, index=idx)
    print(f"[boll] {t} 야후에 없는 {len(new)}일을 네이버로 보충: {[d for d, _, _ in new]}")
    return pd.concat([h, add]).sort_index()


def collect():
    import yfinance as yf
    data = {}
    for t, name, key in TICKERS:
        try:
            h = yf.Ticker(t).history(period="max")
        except Exception as e:
            print(f"[boll] {key} 못 받음({type(e).__name__}) - 뺌")
            continue
        h = fill_recent(t, h)
        if h is None or len(h) < 500:
            print(f"[boll] {key} 자료 부족 - 뺌")
            continue
        h = h[h["Close"].notna()]
        daily = [(f"{i:%Y-%m-%d}", float(v)) for i, v in h["Close"].items()]
        vols = [float(x) for x in h["Volume"].fillna(0)]
        print(f"[boll] {key} 일봉 {len(daily)}개 ({daily[0][0]}~{daily[-1][0]}) 거래량 최근 5일 {[int(x) for x in vols[-5:]]}")
        data[key] = {}
        for tf in TFD:
            c, v = resample(daily, vols, tf)
            data[key][tf] = stats(c, v, tf)
    return data


def main(mode="preview"):
    p = os.path.join(ROOT, "lab", "boll.json")
    data = json.load(open(p, encoding="utf-8")) if mode == "local" else collect()
    if mode != "local":
        json.dump(data, open(p, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    if mode == "preview":       # 로그 가림(***: 여러 줄 비밀값의 '{'·'}' 줄 등)에 안 걸리게 바이트마다 '.'로 띄운 16진수로
        print("[boll-hex]", ".".join(f"{b:02x}" for b in json.dumps(data, separators=(",", ":")).encode()))
    h = section(data)
    open(os.path.join(ROOT, "lab", "boll.html"), "w", encoding="utf-8").write(h)
    for k, d in data.items():
        for tf, s in (d or {}).items():
            if s:
                print(f"[boll] {k} {tf} {s['date']} 종가 {s['close']} %B {s['pb']} 폭 {s['width']}%({s['width_rank']}) RSI {s['rsi']} "
                      f"MA {s['ma_a']}/{s['ma_b']} 거래량 {s.get('vol_ratio')}")
                print("[boll]  ", together(s, tf))
    return 0


if __name__ == "__main__":
    sys.exit(main(*(sys.argv[1:2] or ["preview"])))
