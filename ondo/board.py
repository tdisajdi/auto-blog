"""온도판(데이터 페이지) 시제품 - 2026-11-11 사용자 결정. AI 호출 없이 공개 시세로 '1년 범위 속 지금 위치'를 그린다.
- 온도 = 지난 1년 최저 0° ~ 최고 100° 사이 지금 값의 위치(사실 숫자, 해석이 갈리지 않음). 매수·매도 판단 문구는 넣지 않는다.
- 예전 '종합 시장 온도'(가중치·밸류에이션 근사)는 시제품에서 뺐다 - 근거를 설명하기 어려운 숫자는 데이터 페이지 신뢰를 깎는다.
- 워드프레스 '페이지'(주소 ondo-board)로 비공개 초안. 공개 페이지는 건드리지 않음(site_pages/upload.py 보호 장치)."""
import html
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# (티커, 이름, 단위, 소수 자리, 높을 때/낮을 때 무엇을 뜻하나 - 사실 설명만)
ITEMS = [
    ("KRW=X", "원/달러 환율", "원", 1, "높을수록 원화가 약함(달러로 사는 해외 자산은 원화로 비싸짐)"),
    ("^TNX", "미국 10년물 국채 금리", "%", 3, "높을수록 채권 가격은 낮음(금리와 채권 가격은 반대로 움직임)"),
    ("^VIX", "변동성 지수(VIX)", "", 2, "높을수록 시장이 앞으로 크게 움직일 거라고 보는 정도가 큼"),
    ("BZ=F", "브렌트유", "달러/배럴", 2, "가장 가까운 만기 선물 가격 - 만기 교체 때 하루 값이 튈 수 있음"),
    ("GC=F", "금", "달러/온스", 1, "가장 가까운 만기 선물 가격"),
    ("^GSPC", "S&P 500", "", 0, "미국 대형주 500개 지수(배당 제외)"),
    ("^KS11", "코스피", "", 0, "한국 유가증권시장 지수(배당 제외)"),
]


# 영어판(11-19 사용자: 영어 화면에도 온도판) - 티커별 (이름, 단위, 뜻)
EN = {
    "KRW=X": ("KRW per USD", "KRW", "Higher means a weaker won (overseas assets bought in dollars cost more in won)"),
    "^TNX": ("US 10-year Treasury yield", "%", "Higher means lower bond prices (yields and bond prices move in opposite directions)"),
    "^VIX": ("Volatility index (VIX)", "", "Higher means the market expects bigger moves ahead"),
    "BZ=F": ("Brent crude", "USD/bbl", "Front-month futures price - the value can jump on the day the contract rolls"),
    "GC=F": ("Gold", "USD/oz", "Front-month futures price"),
    "^GSPC": ("S&P 500", "", "Index of 500 large US companies (excluding dividends)"),
    "^KS11": ("KOSPI", "", "Korea's main stock market index (excluding dividends)"),
}


def band_en(pos):
    return "very high for the past year" if pos >= 85 else "high for the past year" if pos >= 60 else \
        "around the middle of the past year" if pos > 40 else "low for the past year" if pos > 15 else "very low for the past year"


def long_pos(close, years):
    """최근 N년 범위 속 지금 위치(0~100). 자료가 그 기간의 90%를 못 덮으면 None(11-12 3년·5년 추가)."""
    import pandas as pd
    c = close.dropna()
    if c.empty:
        return None
    start = c.index[-1] - pd.Timedelta(days=round(365.25 * years))
    w = c[c.index >= start]
    if (w.index[-1] - w.index[0]).days < 365.25 * years * 0.9:
        return None
    lo, hi, last = float(w.min()), float(w.max()), float(w.iloc[-1])
    return round((last - lo) / (hi - lo) * 100) if hi > lo else 50


def card_stats(close):
    """close: 일별 종가(pandas Series, 최대 5년). 1년 기준: 지금 값·1년 최저/최고(날짜)·위치·평균 대비·1주·1달 변화.
    더 긴 자료가 있으면 3년·5년 범위 속 위치도(long). 자료가 짧으면 None."""
    import pandas as pd
    full = close.dropna()
    if len(full) < 60:
        return None
    c = full[full.index >= full.index[-1] - pd.Timedelta(days=365)]
    last = float(c.iloc[-1])
    lo, hi = float(c.min()), float(c.max())
    pos = (last - lo) / (hi - lo) * 100 if hi > lo else 50.0
    avg = float(c.mean())
    pick = lambda n: float(c.iloc[-1 - n]) if len(c) > n else None
    w, m = pick(5), pick(21)
    return {"last": last, "lo": lo, "hi": hi, "lo_date": f"{c.idxmin():%Y-%m-%d}", "hi_date": f"{c.idxmax():%Y-%m-%d}",
            "pos": round(pos), "vs_avg": (last / avg - 1) * 100, "w1": (last / w - 1) * 100 if w else None,
            "m1": (last / m - 1) * 100 if m else None, "as_of": f"{c.index[-1]:%Y-%m-%d}",
            "long": {y: long_pos(full, y) for y in (3, 5)}}


def band(pos):
    """위치를 말로 - 사실 묘사만(좋다/나쁘다 없음)."""
    return "지난 1년 중 아주 높은 편" if pos >= 85 else "지난 1년 중 높은 편" if pos >= 60 else \
        "지난 1년 중간쯤" if pos > 40 else "지난 1년 중 낮은 편" if pos > 15 else "지난 1년 중 아주 낮은 편"


def _fmt(v, d):
    return f"{v:,.{d}f}"


def _pct(v):
    return "-" if v is None else f"{v:+.1f}%"


CODE = {"KRW=X": "USD/KRW", "^TNX": "US 10Y", "^VIX": "VIX", "BZ=F": "BRENT", "GC=F": "GOLD", "^GSPC": "S&P 500", "^KS11": "KOSPI"}
TEMP_COLORS = ["#3d6dff", "#2bb3c0", "#f4c44e", "#ff8a3d", "#ec4a37"]   # theme/ondo.css 온도 5색(차가움→뜨거움)
CELLS = 20


def temp_color(pos):
    return TEMP_COLORS[min(4, max(0, int(pos) // 20))]


def mini_bar(label, pos):
    """3년·5년 위치: 작은 20칸 막대 한 줄(지금 칸만 진하게)."""
    if pos is None:
        return ""
    now = min(CELLS - 1, max(0, round(pos / 100 * (CELLS - 1))))
    cells = "".join(f'<i class="obp-m{" is-now" if i == now else ""}" style="{("background:" + TEMP_COLORS[min(4, i * 5 // CELLS)]) if i <= now else ""}"></i>' for i in range(CELLS))
    # 글자 칸도 div로: 워드프레스 자동 문단이 div 옆 span을 <p>로 감싸 줄이 깨졌음(11-12 실제 화면)
    return f'<div class="obp-mrow"><div class="obp-ml">{label}</div><div class="obp-mbar">{cells}</div><div class="obp-mv">{pos}<b class="obp-deg">°</b></div></div>'


def pixel_bar(pos):
    """1년 범위를 20칸 도트 막대로: 지금 위치까지 칸을 온도색으로 채우고, 지금 칸은 테두리로 표시(11-12 픽셀 개편)."""
    now = min(CELLS - 1, max(0, round(pos / 100 * (CELLS - 1))))
    cells = []
    for i in range(CELLS):
        c = TEMP_COLORS[min(4, i * 5 // CELLS)]
        cls = "obp-c is-now" if i == now else "obp-c"
        style = f"background:{c}" if i <= now else ""
        cells.append(f'<i class="{cls}" style="{style}"></i>')
    return f'<div class="obp-bar" role="img" aria-label="1Y {int(pos)}°">{"".join(cells)}</div>'


def render(cards, updated, lang="ko", extra=""):
    """cards: [(item, stats)]. 페이지 HTML(스타일 포함). 11-12 사용자 지적('다 픽셀 컨셉 아니었어?')으로 사이트 개편 디자인에 맞춤:
    밝은 종이 카드 + 굵은 테두리·각진 그림자, 영어 라벨은 도트 글꼴, 1년 범위는 20칸 도트 막대. 숫자·한국어는 읽기 글꼴."""
    css = """<style>
.obp{font-family:var(--o-sans,inherit);color:#18202c}
.obp-kick{font-family:var(--o-px,'Courier New',monospace);font-size:13px;letter-spacing:.14em;color:#10203b;margin:0 0 6px}
.obp-sub{color:#4a5568;font-size:14px;line-height:1.7;margin:0 0 22px}
.obp-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:20px}
.obp-card{background:#fffdf7;border:2px solid #18202c;box-shadow:6px 6px 0 #18202c;padding:0}
.obp-head{display:flex;justify-content:space-between;align-items:center;background:#10203b;color:#fff;padding:8px 12px}
.obp-code{font-family:var(--o-px,'Courier New',monospace);font-size:13px;letter-spacing:.08em}
.obp-chip{width:12px;height:12px;display:inline-block;border:2px solid #fff}
.obp-body{padding:12px 14px 14px}
.obp-name{font-weight:700;font-size:15px;margin:0}
.obp-val{font-size:26px;font-weight:800;margin:2px 0 8px;font-variant-numeric:tabular-nums}
.obp-unit{font-size:12px;color:#5c6575;font-weight:500}
.obp-bar{display:grid;grid-template-columns:repeat(20,1fr);gap:2px;margin:0 0 6px}
.obp-c{display:block;height:12px;background:#e3dccb}
.obp-c.is-now{outline:2px solid #18202c;outline-offset:1px;height:12px}
.obp-scale{display:flex;justify-content:space-between;font-family:var(--o-px,'Courier New',monospace);font-size:10px;color:#5c6575;margin:0 0 8px}
.obp-temp{font-family:var(--o-px,'Courier New',monospace);font-size:18px;font-weight:700;color:#18202c}
.obp-long{margin:4px 0 8px;display:grid;gap:4px}
.obp-mrow p{margin:0}
.obp-mrow{display:grid;grid-template-columns:28px 1fr 40px;align-items:center;gap:8px}
.obp-ml,.obp-mv{font-family:var(--o-px,'Courier New',monospace);font-size:11px;color:#5c6575}.obp-mv{text-align:right;color:#18202c}
.obp-mbar{display:grid;grid-template-columns:repeat(20,1fr);gap:2px}
.obp-m{display:block;height:6px;background:#e3dccb}.obp-m.is-now{outline:1px solid #18202c;outline-offset:1px}
.obp-deg{font-family:var(--o-sans,sans-serif);font-weight:700}
.obp-band{font-size:13px;color:#4a5568}
.obp-row{font-size:12.5px;color:#4a5568;line-height:1.7;font-variant-numeric:tabular-nums}
.obp-note{font-size:12px;color:#5c6575;margin-top:6px;border-top:1px dashed #e3dccb;padding-top:6px}
.obp-sec{margin-top:32px;background:#fffdf7;border:2px solid #18202c;box-shadow:6px 6px 0 #e3dccb;padding:18px 20px;font-size:14.5px;line-height:1.8}
.obp-sec h3{font-size:17px;margin:0 0 6px}
.obp-sec h3 span{font-family:var(--o-px,'Courier New',monospace);font-size:12px;color:#5c6575;letter-spacing:.1em;margin-right:8px}
@media (max-width:520px){.obp-grid{grid-template-columns:1fr}}
</style>"""
    en = lang == "en"
    sub = (f'The lowest value of the past year is 0° and the highest is 100°; the board shows where the current value sits in that range. As of {html.escape(updated)} · Data: Yahoo Finance · Updated every morning (Korea time)'
           if en else f'지난 1년 가장 낮았던 값을 0°, 가장 높았던 값을 100°로 놓고 지금 값의 위치를 보여 줍니다. {html.escape(updated)} 기준 · 자료: Yahoo Finance · 매일 아침 갱신')
    out = [css, '<div class="obp">', '<p class="obp-kick">ONDO BOARD · 1 YEAR RANGE</p>',
           f'<p class="obp-sub">{sub}</p>',
           '<div class="obp-grid">']
    for (tk, name, unit, d, meaning), s in cards:
        if en:
            name, unit, meaning = EN.get(tk, (name, unit, meaning))
        bd = band_en(s["pos"]) if en else band(s["pos"])
        r1 = (f'1Y low {_fmt(s["lo"], d)} ({s["lo_date"]}) · high {_fmt(s["hi"], d)} ({s["hi_date"]})' if en
              else f'1년 최저 {_fmt(s["lo"], d)} ({s["lo_date"]}) · 최고 {_fmt(s["hi"], d)} ({s["hi_date"]})')
        r2 = (f'vs 1Y average {_pct(s["vs_avg"])} · 1W {_pct(s["w1"])} · 1M {_pct(s["m1"])}' if en
              else f'1년 평균 대비 {_pct(s["vs_avg"])} · 1주 {_pct(s["w1"])} · 1달 {_pct(s["m1"])}')
        close = "close" if en else "종가"
        out.append(
            f'<div class="obp-card" data-t="{min(4, int(s["pos"]) // 20)}"><div class="obp-head"><span class="obp-code">{html.escape(CODE.get(tk, tk))}</span>'
            f'<span class="obp-chip" style="background:{temp_color(s["pos"])}"></span></div><div class="obp-body">'
            f'<p class="obp-name">{html.escape(name)}</p>'
            f'<div class="obp-val">{_fmt(s["last"], d)} <span class="obp-unit">{html.escape(unit)}</span></div>'
            f'{pixel_bar(s["pos"])}<div class="obp-scale"><span>LOW 0<b class="obp-deg">°</b></span><span>HIGH 100<b class="obp-deg">°</b></span></div>'
            + (f'<div class="obp-long">{mini_bar("3Y", s.get("long", {}).get(3))}{mini_bar("5Y", s.get("long", {}).get(5))}</div>' if any(v is not None for v in (s.get("long") or {}).values()) else "")
            + f'<div><span class="obp-temp">{s["pos"]}<b class="obp-deg">°</b></span> <span class="obp-band">· {bd}</span></div>'
            f'<div class="obp-row">{r1}</div>'
            f'<div class="obp-row">{r2}</div>'
            f'<div class="obp-note">{html.escape(meaning)} · {s["as_of"]} {close}</div></div></div>')
    out.append('</div>')
    out.append(extra)      # 12-11 사용자: 카드 아래 볼린저밴드 칸(ondo/boll.py, 일봉·주봉·월봉 탭). 자료 못 받으면 빈 문자열
    # 11-20: 글 화면 오른쪽 계기판이 읽는 숫자(같은 계산값만 - 새 숫자 없음). 숨은 div의 data-json(스크립트 막힘 걱정 없음)
    data = {"updated": updated, "items": [
        {"t": tk, "name": (EN.get(tk, (name,))[0] if en else name), "unit": (EN.get(tk, (name, unit))[1] if en else unit),
         "value": _fmt(s["last"], d), "pos": s["pos"], "as_of": s["as_of"]} for (tk, name, unit, d, meaning), s in cards]}
    out.append(f'<div id="ondo-board-data" hidden data-json="{html.escape(json.dumps(data, ensure_ascii=False), quote=True)}"></div>')
    if en:
        out.append('<div class="obp-sec"><h3><span>HOW TO READ</span>Reading the temperature</h3>'
                   '<p>The temperature only means "where the current value sits within the past year\'s range". 100° does not mean it cannot go higher, and 0° does not mean it has hit bottom. '
                   'It is a quick way to tell, when you see the same number in the news, whether it is high or low by the standard of the past year.</p></div>')
        out.append('<div class="obp-sec"><h3><span>METHOD</span>How it is calculated</h3>'
                   '<p>Temperature = (current value − 1-year low) ÷ (1-year high − 1-year low) × 100. Versus 1-year average = current value ÷ average of daily closes over the past year − 1. '
                   '1-week and 1-month changes compare with the close 5 and 21 trading days earlier. Oil and gold use front-month futures, so values can jump when the contract rolls. '
                   'Indices are price-only, excluding dividends. Indicators whose data could not be fetched are left out that day. The 20 cells split 0°–100° into steps of about 5°. The large bar and the temperature use the 1-year range; the small bars (3Y·5Y) apply the same calculation to the past 3 and 5 years - a longer period means a wider range, so the same value can show a different temperature.</p>'
                   '<p>This page is not investment advice (<a href="/en/disclaimer-en/">Disclaimer</a>).</p></div>')
        out.append('</div>')
        return "\n".join(out)
    out.append('<div class="obp-sec"><h3><span>HOW TO READ</span>온도를 읽는 법</h3>'
               '<p>온도는 "지금 값이 지난 1년 범위에서 어디쯤인가"만 뜻합니다. 100°라고 더 오를 수 없다는 뜻이 아니고, 0°라고 바닥이라는 뜻도 아닙니다. '
               '같은 숫자를 뉴스에서 봤을 때 "1년 기준으로 높은 편인지 낮은 편인지"를 바로 가늠하는 용도입니다.</p></div>')
    out.append('<div class="obp-sec"><h3><span>METHOD</span>계산 방법</h3>'
               '<p>온도 = (지금 값 − 1년 최저) ÷ (1년 최고 − 1년 최저) × 100. 1년 평균 대비 = 지금 값 ÷ 최근 1년 일별 종가 평균 − 1. '
               '1주·1달 변화 = 5거래일·21거래일 전 종가와 비교. 원유·금은 가장 가까운 만기 선물이라 만기 교체 시점에 값이 튈 수 있습니다. '
               '지수는 배당을 뺀 가격입니다. 자료를 받지 못한 지표는 그날 빠집니다. 막대 20칸은 0°~100°를 5° 남짓씩 나눈 것입니다. 큰 막대와 온도 숫자는 1년 기준이고, 아래 작은 막대(3Y·5Y)는 같은 계산을 최근 3년·5년 범위로 한 것입니다 - 기간이 길수록 범위가 넓어져 같은 값이라도 온도가 달라질 수 있습니다.</p>'
               '<p>이 페이지는 투자 권유가 아닙니다(<a href="/disclaimer/">면책 안내</a>).</p></div>')
    out.append('</div>')
    return "\n".join(out)


def build():
    import yfinance as yf
    cards = []
    for it in ITEMS:
        try:
            from ondo.boll import (
                fill_recent,  # 12-12: 마지막 거래일 빠짐 보충(1달·코스피는 네이버)
            )
            c = fill_recent(it[0], yf.Ticker(it[0]).history(period="5y"))["Close"].dropna()
            s = card_stats(c)
            if s:
                cards.append((it, s))
            else:
                print(f"ℹ️ {it[1]}: 자료 부족 - 뺌")
        except Exception as e:
            print(f"ℹ️ {it[1]}: 못 받음({type(e).__name__}) - 뺌")
    bko = ben = ""
    try:                                   # 12-11 볼린저밴드 칸 - 실패해도 온도판 카드 갱신은 그대로
        from ondo import boll
        bd = boll.collect()
        bko, ben = boll.section(bd, "ko"), boll.section(bd, "en")
        print(f"볼린저밴드 칸: {len(bko)}자 / 영어 {len(ben)}자")
    except Exception as e:
        print("ℹ️ 볼린저밴드 칸 건너뜀:", type(e).__name__, str(e)[:120])
    from ondo.config import kst_now
    now = kst_now()
    ln = ""
    try:                                   # 12-17 S2 살아 있는 글 '최신 숫자' 칸 자료 - 실패해도 온도판은 그대로(글 화면은 칸을 안 그림)
        from ondo import living
        ln = living.div(living.collect(f"{now:%Y-%m-%d}"), f"{now:%Y-%m-%d}")
    except Exception as e:
        print("ℹ️ 최신 숫자 칸 자료 건너뜀:", type(e).__name__, str(e)[:120])
    return (cards, render(cards, f"{now:%Y-%m-%d %H:%M} (한국 시간)", extra=bko) + ln,
            render(cards, f"{now:%Y-%m-%d %H:%M} KST", "en", extra=ben) + ln)


MARK = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lab", "board_refreshed.txt")


def refresh_if_due():
    """12-12: 깃허브 예약(22:30 UTC 아침 잡)이 매일 5~13시간 늦게 돎(12-05~12-11 실제 시작 12:22~20:39 KST).
    10분 점검(외부 알람)에서 불러, 한국 07:40 지났고 오늘 아직 안 했으면 온도판·소개 엽서 갱신."""
    from ondo.config import kst_now
    now = kst_now()
    today = f"{now:%Y-%m-%d}"
    done = open(MARK).read().strip() if os.path.exists(MARK) else ""
    if done == today or (now.hour, now.minute) < (7, 40):
        print(f"아침 갱신 안전망: 할 일 없음(마지막 {done or '없음'}, 지금 {now:%H:%M} KST)")
        return 0
    rc = main("refresh")
    try:
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site_pages"))
        import upload
        for sl in ("about-ondo", "about-ondo-en"):
            print(sl, upload.refresh_slug(sl))
    except Exception as e:
        print("소개 엽서 갱신 건너뜀:", type(e).__name__)
    return rc


def main(status="draft"):
    if status == "refresh-if-due":
        return refresh_if_due()
    cards, page, page_en = build()
    print(f"온도판 카드 {len(cards)}/{len(ITEMS)}개")
    if len(cards) < 4:
        print("카드가 너무 적어 올리지 않음")
        return 1
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site_pages"))
    import upload
    pg = {"slug": "ondo-board", "title": "ONDO BOARD · 1년 범위로 보는 지금", "html": page,
          "excerpt": "환율·금리·유가·금·코스피·S&P 500이 지난 1년 범위 중 지금 어디쯤인지 매일 아침 숫자로 보여 주는 온도판입니다. 해석 없이 숫자만 갱신합니다."}
    # refresh: 매일 아침 숫자만 바꿈(공개 여부 그대로 - 11-12). draft: 처음 만들 때(공개 페이지는 안 건드림)
    try:   # 11-20: 매일 한 번 사이트맵 캐시도 비움(승인 흐름으로 공개된 글이 사이트맵에서 빠지지 않게)
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        from site_pages.pll_plugin import flush_sitemap
        flush_sitemap()
    except Exception as e:
        print("사이트맵 캐시 비우기 건너뜀:", type(e).__name__)
    pg_en = {"slug": "ondo-board-en", "title": "ONDO BOARD · Where things stand in their 1-year range", "html": page_en,
             "excerpt": "Exchange rates, rates, oil, gold, KOSPI and the S&P 500: where each sits in its past 1-year range, updated every morning with numbers only."}
    if status == "en-create":
        # 영어판 처음 만들기(11-19): 임시로 올림 → 한국어 온도판과 연결 → 공개
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        import requests

        from site_pages import pll_plugin
        ok, msg = upload.upsert_page(pg_en, "draft")
        print(("✅ " if ok else "❌ ") + msg)
        h, S = pll_plugin._auth()
        base = f"https://public-api.wordpress.com/rest/v1.1/sites/{S}/posts/"
        ids = {k: requests.get(base + "slug:" + sl, headers=h, params={"fields": "ID,status"}, timeout=20).json() for k, sl in (("ko", "ondo-board"), ("en", "ondo-board-en"))}
        code, j = pll_plugin.call("POST", "/ondo/v1/link", {"translations": {k: v["ID"] for k, v in ids.items()}})
        print("연결:", code, (j or {}).get("linked") if isinstance(j, dict) else j)
        if ids["en"].get("status") != "publish":
            r = requests.post(base + str(ids["en"]["ID"]), headers=h, data={"status": "publish"}, timeout=30)
            print("공개:", r.status_code, (r.json() or {}).get("URL") if r.ok else r.text[:150])
        return 0
    ok, msg = upload.refresh_page(pg) if status == "refresh" else upload.upsert_page(pg, status)
    print(("✅ " if ok else "❌ ") + msg)
    if status == "refresh":              # 영어판이 있으면 같이 숫자 갱신(없으면 건너뜀)
        ok2, msg2 = upload.refresh_page(pg_en)
        print(("✅ " if ok2 else "ℹ️ ") + msg2)
        try:                             # 12-12 시장 체온계도 같은 아침에(실패해도 온도판 갱신은 그대로)
            sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            from ondo import heat_page
            print("시장 체온계:", "갱신" if heat_page.main("refresh") == 0 else "건너뜀(어제 값 그대로)")
            from site_pages import data_hub          # 데이터 모음의 오늘 체온 숫자도 같이
            its = [{"t": it[0], "value": s["last"], "pos": s["pos"], "as_of": s["as_of"]} for it, s in cards]
            print("데이터 모음:", "갱신" if data_hub.main("refresh", its) == 0 else "건너뜀")
        except Exception as e:
            print("시장 체온계 갱신 건너뜀:", type(e).__name__)
        if ok:                           # 12-12 오늘 했음 표시(10분 점검의 아침 갱신 안전망이 다시 안 하게)
            from ondo.config import kst_now
            open(MARK, "w").write(f"{kst_now():%Y-%m-%d}\n")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "draft"))
