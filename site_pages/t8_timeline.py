"""세계 시장 큰 사건 연표(T8) - 지수 그래프 + 연대별 사건 목록(사건마다 4개 지수 표) + 지금 낙폭 + TOP 10 + 위기 겹쳐 보기.
모양은 사용자가 고른 3판 시안(lab/mock/t8-timeline-v3, DECISIONS 79·80) 그대로. 만들기는 애드센스 신청(12-11) 뒤, 공개는 사용자 확인 뒤.

  python site_pages/t8_timeline.py preview   # 자료만 받아 lab/t8_timeline.json·html (올리지 않음) - 깃허브 실행 site_pages=t8-timeline
  python site_pages/t8_timeline.py draft     # 비공개 초안 페이지로 (공개는 사용자 확인 뒤)
  python site_pages/t8_timeline.py publish   # 공개(사용자 확인 뒤), 이미 공개면 숫자만 갱신

숫자는 모두 코드가 Yahoo Finance 일별 종가(배당 빼고 가격만)로 계산한다. 손으로 적은 숫자는 없다(사건 날짜·설명만 사람이 정함).
사건 표 계산(페이지 '계산 방법'에도 같은 말):
- 내린 사건: 사건 기간 안 가장 낮은 종가(저점) / 사건 시작 12개월 전부터 저점까지 가장 높은 종가(고점). 걸린 기간 = 고점→저점,
  고점 회복까지 = 저점 다음 처음으로 고점 종가 이상으로 닫은 날까지. 끝이 없는 사건은 시작부터 6개월을 기간으로 본다.
- 오른 사건: 사건 시작 달 가장 낮은 종가(저점) → 사건 기간 안 가장 높은 종가(고점). 끝이 없는 사건은 12개월, 끝이 ''이면 지금까지.
"""
import html
import json
import os
import sys
from datetime import date, datetime, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

SLUG = "market-events-timeline"
TITLE = "세계 증시 폭락·급등 연표: 블랙먼데이부터 AI 상승까지"
IDX = [("spx", "^GSPC", "S&P 500"), ("n225", "^N225", "닛케이 225"), ("kospi", "^KS11", "코스피"), ("dax", "^GDAXI", "DAX")]
FX = ("usdkrw", "KRW=X")
YAHOO_PAGE = "https://finance.yahoo.com/quote/{t}/history/"

# 사건(날짜·설명은 실제, 최종 목록은 주간 회의). end: None=한 시점 사건, ''=지금도 이어짐. src: (기관·언론 이름, 주소)
EVENTS = [
    dict(d="1987-10", end=None, up=False, ko=("블랙먼데이", "프로그램 매매와 고평가 우려가 겹침", "10월 19일 하루에 미국 주가가 크게 떨어짐"),
         src=[("Federal Reserve History", "https://www.federalreservehistory.org/essays/stock-market-crash-of-1987")]),
    dict(d="1995-01", end="2000-03", up=True, ko=("닷컴 상승", "인터넷 기업에 대한 기대가 커짐", "기술주 중심으로 오래 오름"),
         src=[("Federal Reserve", "https://www.federalreserve.gov/boarddocs/speeches/1996/19961205.htm")]),
    dict(d="1997-07", end="1998-06", up=False, ko=("아시아 외환위기", "달러 빚이 많던 아시아 나라에서 돈이 빠져나감", "태국 바트화 폭락 뒤 한국은 IMF 구제금융"),
         src=[("Federal Reserve History", "https://www.federalreservehistory.org/essays/asian-financial-crisis")]),
    dict(d="2000-03", end="2002-10", up=False, ko=("닷컴 붕괴", "이익 없는 기업 주가가 버티지 못함", "나스닥 중심으로 2년 넘게 내림"),
         src=[("NBER", "https://www.nber.org/news/business-cycle-dating-committee-announcement-july-17-2003"),
              ("BIS", "https://www.bis.org/publ/arpdf/ar2001e1.htm")]),
    dict(d="2008-09", end="2009-03", up=False, ko=("리먼 브러더스 파산", "미국 주택 대출 부실이 금융회사로 번짐", "세계 금융시장이 함께 흔들림"),
         src=[("Federal Reserve History", "https://www.federalreservehistory.org/essays/great-recession-of-200709")]),
    dict(d="2009-03", end=None, up=True, ko=("미국 양적완화 확대", "연준이 국채·주택채권을 대규모로 사들이기로 함", "금융위기 바닥 뒤 긴 상승의 출발점"),
         src=[("Federal Reserve", "https://www.federalreserve.gov/newsevents/pressreleases/monetary20090318a.htm")]),
    dict(d="2011-08", end=None, up=False, ko=("미국 신용등급 강등·유럽 재정위기", "S&P가 미국 신용등급을 처음 낮추고 남유럽 나라 빚 걱정이 커짐", "8월 초 세계 주가가 함께 내림"),
         src=[("BIS", "https://www.bis.org/publ/qtrpdf/r_qt1109a.htm"),
              ("Federal Reserve History", "https://www.federalreservehistory.org/essays/great-recession-and-its-aftermath")]),
    dict(d="2015-06", end="2015-08", up=False, ko=("중국 증시 폭락", "빚을 낸 주식 투자가 몰린 뒤 거품이 꺼짐", "상하이 증시가 크게 내리고 8월 위안화 절하로 세계 시장도 흔들림"),
         src=[("BIS", "https://www.bis.org/publ/qtrpdf/r_qt1509a.htm"), ("IMF", "https://www.imf.org/en/News/Articles/2015/09/28/04/53/socar081415a")]),
    dict(d="2018-03", end="2018-12", up=False, ko=("미중 무역전쟁", "미국과 중국이 서로 관세를 올림", "연말에 금리 걱정까지 겹쳐 주가가 내림"),
         src=[("USTR", "https://ustr.gov/issue-areas/enforcement/section-301-investigations/section-301-china")]),
    dict(d="2020-02", end="2020-03", up=False, ko=("코로나19 폭락", "전염병으로 경제 활동이 멈춤", "몇 주 만에 크게 떨어진 뒤 빠르게 회복"),
         src=[("WHO", "https://www.who.int/director-general/speeches/detail/who-director-general-s-opening-remarks-at-the-media-briefing-on-covid-19---11-march-2020"),
              ("WHO", "https://www.who.int/news/item/27-04-2020-who-timeline---covid-19"),
              ("Federal Reserve", "https://www.federalreserve.gov/newsevents/pressreleases/monetary20200315a.htm")]),
    dict(d="2022-01", end="2022-10", up=False, ko=("금리 급등", "물가를 잡으려 미국 금리가 빠르게 오름", "주식과 채권이 함께 내림"),
         src=[("Federal Reserve", "https://www.federalreserve.gov/newsevents/pressreleases/monetary20220316a.htm")]),
    dict(d="2022-11", end="", up=True, ko=("ChatGPT와 AI 상승", "생성형 AI 공개 뒤 반도체·빅테크에 돈이 몰림", "엔비디아 등 AI 관련주 중심으로 오름"),
         src=[("OpenAI", "https://openai.com/index/chatgpt/")]),
    # 12-11 회장 점검: TOP 10에 2024-08-05(닛케이 −12.4%)·2025-04-10(닛케이 +9.1%)이 있는데 사건 줄이 없어 더함
    dict(d="2024-08", end=None, up=False, ko=("엔 캐리 청산 급락", "일본 금리 인상과 미국 경기 걱정이 겹쳐 엔화로 빌린 투자금이 한꺼번에 빠짐", "8월 5일 닛케이·코스피가 하루에 크게 떨어진 뒤 곧 반등"),
         src=[("BIS", "https://www.bis.org/publ/bisbull90.htm"), ("BIS", "https://www.bis.org/publ/qtrpdf/r_qt2409.htm")]),
    dict(d="2025-04", end=None, up=False, ko=("미국 상호관세 충격", "미국이 거의 모든 나라 수입품에 관세를 매기겠다고 발표", "4월 초 세계 주가가 크게 떨어졌다가 관세 유예 발표 뒤 반등"),
         src=[("White House", "https://www.whitehouse.gov/presidential-actions/2025/04/regulating-imports-with-a-reciprocal-tariff-to-rectify-trade-practices-that-contribute-to-large-and-persistent-annual-united-states-goods-trade-deficits/"),
              ("BIS", "https://www.bis.org/publ/qtrpdf/r_qt2506a.htm"), ("BIS", "https://www.bis.org/publ/arpdf/ar2025e1.htm")]),
    # 12-11: 코스피 지금 −44%·하루 ±10%대가 2026에 몰렸는데 줄이 없었음. 원인은 여러 매체가 같은 날 같은 말을 한 것만(기사 주소는 gnews_url로 풀어 열림·제목 확인)
    dict(d="2026-06", end=None, up=False, ko=("2026 코스피 급락", "반도체주 중심으로 사상 최고까지 오른 뒤 반도체 걱정이 커짐", "6~7월 하루 10% 안팎 폭락과 서킷브레이커가 여러 번 나왔고, 7월 31일엔 하루 상승률 역대 최대"),
         src=[("연합뉴스", "https://www.yna.co.kr/view/AKR20260713080352008"),
              ("조선일보", "https://www.chosun.com/economy/money/2026/07/28/KEVYTCO7S5FI5AX4QOQMWSPXK4/"),
              ("한국경제", "https://www.hankyung.com/article/2026073172426")]),
]
OVERLAY = ["1987-10", "2000-03", "2008-09", "2020-02", "2022-01"]   # 위기 겹쳐 보기(S&P 500) - 시안과 같은 다섯


# ---------------------------------------------------------------- 자료 받기(깃허브 실행)
def _yahoo_daily(ticker):
    import yfinance as yf
    df = yf.Ticker(ticker).history(period="max", interval="1d", auto_adjust=False)
    s = df["Close"].dropna()
    return {d.strftime("%Y-%m-%d"): round(float(v), 4) for d, v in s.items() if v > 0}


def _check_sources():
    """사건마다 후보 출처를 차례로 열어 처음 200인 것을 고름 + 페이지 제목(회장이 내용이 맞는지 봄). {사건 날짜: [이름, 주소, 응답, 제목]}"""
    import re
    import requests
    out = {}
    for e in EVENTS:
        tried = []
        for name, u in e["src"]:
            try:
                r = requests.get(u, timeout=20, headers={"User-Agent": "Mozilla/5.0"}, allow_redirects=True)
                if r.status_code >= 500:          # 12-11 연준 연설 503 - 일시 오류면 한 번 더
                    import time
                    time.sleep(5)
                    r = requests.get(u, timeout=20, headers={"User-Agent": "Mozilla/5.0"}, allow_redirects=True)
                m = re.search(r"<title[^>]*>(.*?)</title>", r.text[:20000], re.S | re.I)
                tried.append([name, u, r.status_code, html.unescape(m.group(1)).strip()[:140] if m else ""])
            except Exception as ex:
                tried.append([name, u, type(ex).__name__, ""])
            if tried[-1][2] == 200:
                break
        out[e["d"]] = tried
    return out


CROSS = {"spx": "SPY", "n225": "1321.T", "kospi": "069500.KS", "dax": "EXS1.DE"}   # 지수 숫자 대조용 ETF(같은 날 움직임)


def _cross_check(raw):
    """지수 TOP 하루 변동·지금 낙폭이 Yahoo 자료 오류가 아닌지, 같은 지수를 따르는 ETF의 같은 날 변동으로 대조(회장이 봄)."""
    out = {}
    for k, etf in CROSS.items():
        try:
            e = sorted(_yahoo_daily(etf).items())
        except Exception as ex:
            out[k] = type(ex).__name__
            continue
        ch = {e[i][0]: round((e[i][1] / e[i - 1][1] - 1) * 100, 1) for i in range(1, len(e))}
        s = sorted(raw[k].items())
        top = top_moves(s, 5)
        out[k] = {"etf": etf, "days": [[t["fd"], t["f"], ch.get(t["fd"])] for t in top] + [[t["rd"], t["r"], ch.get(t["rd"])] for t in top],
                  "now": [now_stats(s)["dd"], now_stats(e)["dd"] if e else None]}
        # 12-11: 코스피 2026-07-31 지수 +17.9% vs ETF +24.2% - 앞뒤 며칠 종가를 둘 다 남겨 빈 날·튀는 값을 직접 봄
        ed = dict(e)
        out[k]["near"] = {t[0]: [[d, round(v, 2), ed.get(d)] for d, v in s if abs((_d(d) - _d(t[0])).days) <= 4]
                          for t in out[k]["days"] if t[0] >= "2024" and (t[2] is None or abs(t[1] - t[2]) > 2)}
    return out


def collect():
    raw = {k: _yahoo_daily(t) for k, t, _ in IDX}
    raw[FX[0]] = _yahoo_daily(FX[1])
    return {"raw": raw, "src_status": _check_sources(), "cross": _cross_check(raw), "fetched": datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")}


# ---------------------------------------------------------------- 계산(인터넷 없이 시험할 수 있게 분리)
def _d(s):
    return datetime.strptime(s[:10], "%Y-%m-%d").date()


def _month_end(ym):
    y, m = map(int, ym.split("-"))
    nxt = date(y + (m == 12), m % 12 + 1, 1)
    return nxt - timedelta(days=1)


def _add_months(ym, n):
    y, m = map(int, ym.split("-"))
    t = y * 12 + m - 1 + n
    return f"{t // 12:04d}-{t % 12 + 1:02d}"


def _span(a, b):
    """두 날짜 사이를 '○일'(60일 미만) 또는 '약 ○개월'로."""
    days = (_d(b) - _d(a)).days
    if days < 60:
        return f"{days}일"
    mo = round(days / 30.44)
    return f"약 {mo}개월" if mo < 24 else f"약 {days / 365.25:.1f}년"


def event_stats(series, e, today=None):
    """한 지수(날짜순 [(날짜, 종가)])·한 사건 → 표 한 줄(dict) 또는 None(자료가 사건 전에 없음)."""
    if not series:
        return None
    first = series[0][0]
    start = e["d"] + "-01"
    if e["up"]:
        end_ym = e["end"] if e["end"] else (None if e["end"] == "" else _add_months(e["d"], 12))
    else:
        end_ym = e["end"] if e["end"] else (None if e["end"] == "" else _add_months(e["d"], 2))
    end = (_month_end(end_ym).isoformat() if end_ym else "9999-12-31")
    # 12-11: 끝 날짜 없는 하락(짧은 충격)은 앞뒤 3개월만 봄 - 12개월·6개월로 보니 엔 캐리(2024-08) 코스피 칸에 2024-12 하락이,
    # 관세(2025-04) 닛케이 칸에 2024-07 고점이 섞임. 긴 위기(끝 날짜 있음)는 그대로 12개월 전 고점(2008 리먼 → 2007-10 고점)
    look = _add_months(e["d"], -12 if (e["up"] or e["end"]) else -3) + "-01"
    if first > start:
        return None
    look = max(look, first)            # 자료가 사건 전에 시작했으면 있는 만큼만 거슬러 봄(코스피 1996.12 → 1997 외환위기)
    win = [(d, v) for d, v in series if start <= d <= end]
    if not win:
        return None
    if e["up"]:
        first_month = [(d, v) for d, v in win if d[:7] == e["d"]]
        lo_d, lo = min(first_month or win[:1], key=lambda x: x[1])
        hi_d, hi = max(((d, v) for d, v in win if d >= lo_d), key=lambda x: x[1])
        return {"pct": round((hi / lo - 1) * 100, 1), "from": lo_d, "to": hi_d, "took": _span(lo_d, hi_d)}
    tr_d, tr = min(win, key=lambda x: x[1])
    pk_d, pk = max(((d, v) for d, v in series if look <= d <= tr_d), key=lambda x: x[1])
    rec = next((d for d, v in series if d > tr_d and v >= pk), None)
    last_d, last_v = series[-1]
    return {"pct": round((tr / pk - 1) * 100, 1), "from": pk_d, "to": tr_d, "took": _span(pk_d, tr_d),
            "rec": _span(tr_d, rec) if rec else None, "rec_date": rec,
            "now_vs_peak": None if rec else round((last_v / pk - 1) * 100, 1)}


def now_stats(series):
    hi_d, hi = max(series, key=lambda x: x[1])
    last_d, last = series[-1]
    return {"last": round(last, 2), "date": last_d, "high": round(hi, 2), "high_date": hi_d, "dd": round((last / hi - 1) * 100, 1)}


def top_moves(series, n=10):
    ch = [(series[i][0], (series[i][1] / series[i - 1][1] - 1) * 100) for i in range(1, len(series))
          if (_d(series[i][0]) - _d(series[i - 1][0])).days <= 7]          # 자료가 빈 긴 틈을 하루 변동으로 세지 않음
    falls = sorted(ch, key=lambda x: x[1])[:n]
    rises = sorted(ch, key=lambda x: -x[1])[:n]
    return [{"fd": f[0], "f": round(f[1], 1), "rd": r[0], "r": round(r[1], 1)} for f, r in zip(falls, rises)]


def weekly(series):
    """금요일 기준 주간 마지막 종가 → (첫 금요일, [값 또는 None]) - 날짜를 매번 적지 않아 페이지가 가벼움."""
    by = {}
    for d, v in series:
        dd = _d(d)
        fri = dd + timedelta(days=(4 - dd.weekday()) % 7)
        by[fri] = v
    if not by:
        return None, []
    f0, f1 = min(by), max(by)
    out, k = [], f0
    while k <= f1:
        v = by.get(k)
        out.append(None if v is None else float(f"{v:.4g}"))
        k += timedelta(days=7)
    return f0.isoformat(), out


def overlay(series, e):
    st = event_stats(series, dict(e, up=False))
    if not st:
        return None
    pk_d = _d(st["from"])
    pk = dict(series)[st["from"]]
    pts, nxt = [], 0
    for d, v in series:
        day = (_d(d) - pk_d).days
        if day < 0:
            continue
        if day > 1100:
            break
        if day >= nxt:
            pts.append([day, round((v / pk - 1) * 100, 1)])
            nxt = day + 7
    return {"name": e["d"][:4] + " " + e["ko"][0], "pts": pts}


def compute(data):
    raw = data["raw"]
    ser = {k: sorted(raw.get(k, {}).items()) for k in list(dict.fromkeys([k for k, _, _ in IDX] + [FX[0]]))}
    evs = []
    for i, e in enumerate(sorted(EVENTS, key=lambda x: x["d"]), 1):
        ok = [t for t in (data.get("src_status") or {}).get(e["d"], []) if t[2] == 200]
        src = (ok[0][0], ok[0][1]) if ok else (e["src"][0] if not data.get("src_status") else None)
        evs.append(dict(e, n=i, src=src, rows={k: event_stats(ser[k], e) for k, _, _ in IDX}))
    weeks = {k: weekly(ser[k]) for k in ser}
    starts = {k: ser[k][0][0] if ser[k] else None for k in ser}
    return {"events": evs, "now": {k: now_stats(ser[k]) for k, _, _ in IDX if ser[k]},
            "top": {k: top_moves(ser[k]) for k, _, _ in IDX if ser[k]},
            "weeks": weeks, "starts": starts,
            "overlay": [o for o in (overlay(ser["spx"], e) for e in EVENTS if e["d"] in OVERLAY) if o],
            "src_status": data.get("src_status", {}), "cross": data.get("cross", {}), "fetched": data.get("fetched")}


# ---------------------------------------------------------------- 페이지 HTML
def _dot(s):
    return s.replace("-", ".")


def _when(e):
    return _dot(e["d"]) + ("" if e["end"] is None else " – " + (_dot(e["end"]) if e["end"] else ""))


def _seg(k, arr, on):
    return (f'<div class="t8-seg" data-k="{k}" role="group">'
            + "".join(f'<button type="button" data-i="{i}"' + (' aria-pressed="true"' if i == on else "") + f">{a}</button>"
                      for i, a in enumerate(arr)) + "</div>")


def _pct(v):
    return ("+" if v > 0 else "−" if v < 0 else "") + f"{abs(v):.1f}%"


def _mini(e):
    up = e["up"]
    cols = ["지수", "저점→고점", "걸린 기간"] if up else ["지수", "고점→저점", "걸린 기간", "고점 회복까지"]
    trs = []
    for i, (k, _, name) in enumerate(IDX):
        r = e["rows"].get(k)
        if not r:
            trs.append(f'<tr data-i="{i}"><th>{name}</th><td colspan="{len(cols) - 1}" class="t8-none">이때 자료 없음</td></tr>')
            continue
        cells = f'<td title="{_dot(r["from"])} → {_dot(r["to"])}">{_pct(r["pct"])}</td><td>{r["took"]}</td>'
        if not up:
            cells += f'<td>{r["rec"]}</td>' if r["rec"] else f'<td>아직(고점 대비 {_pct(r["now_vs_peak"])})</td>'
        trs.append(f'<tr data-i="{i}"><th>{name}</th>{cells}</tr>')
    return ('<table class="t8-mini"><thead><tr>' + "".join(f"<th>{c}</th>" for c in cols) + "</tr></thead><tbody>"
            + "".join(trs) + "</tbody></table>")


def build_html(c):
    names = [n for _, _, n in IDX]
    idx5 = names + ["4개 모두"]
    first = min(e["d"] for e in c["events"])[:4]
    lede = (f"<p class=\"t8-lede\">{first}년부터 세계 증시를 크게 움직인 사건을 지수 그래프 한 장에 모았습니다. "
            "사건마다 미국(S&P 500)·일본(닛케이 225)·한국(코스피)·독일(DAX) 지수가 얼마나 떨어지거나 올랐는지, "
            "떨어진 뒤 이전 고점을 되찾기까지 얼마나 걸렸는지를 표로 같이 봅니다. "
            "그때 시장이 몇 도였는지는 <a href=\"https://ondo99.com/market-heat-index/\">시장 체온계</a>의 줄무늬에서 같은 사건 번호로 볼 수 있습니다.</p>")
    now_rows = []
    for k, _, name in IDX:
        s = c["now"].get(k)
        if not s:
            continue
        w = min(100, round(-s["dd"] * 2))
        now_rows.append(f'<tr><th>{name}</th><td>{s["last"]:,.0f}</td><td class="t8-dd"><span class="t8-ddbar"><i style="width:{w}%"></i></span>'
                        f'{_pct(s["dd"])}</td><td>{_dot(s["high_date"])}</td></tr>')
    asof = max(s["date"] for s in c["now"].values())
    now = ('<section class="t8-now"><h2>지금 고점에서 몇 % 아래</h2><table><thead><tr><th>지수</th><th>지금</th><th>고점 대비</th><th>고점 날짜</th></tr></thead><tbody>'
           + "".join(now_rows) + f'</tbody></table><p class="t8-upd">기준일 {_dot(asof)} · 종가 기준</p></section>')
    ctrl = ('<div class="t8-ctrl"><div class="t8-row">' + _seg("idx", idx5, 4)
            + '<label class="t8-krw" hidden><input type="checkbox" id="t8-krw"> 원화로 본 S&amp;P 500</label></div>'
            + '<div class="t8-row">' + _seg("unit", ["주", "월", "년"], 1) + _seg("per", ["전체", "20년", "10년", "5년"], 0)
            + _seg("scale", ["로그", "보통"], 0) + '</div><div class="t8-row">' + _seg("ev", ["전체 사건", "오른 사건", "내린 사건"], 0) + "</div></div>")
    chart = '<div class="t8-chart" id="t8-chartbox"><span class="t8-tag">DATA</span><div id="t8-plot" class="ondo-chart"></div></div>'
    key = ('<p class="t8-key"><span class="is-up">오른 사건</span><span class="is-down">내린 사건</span><span class="t8-note">'
           "가격: Yahoo Finance 종가, 배당 빼고 가격만. 원화 선 = S&amp;P 500 × 원/달러 환율. 로그 눈금은 어느 높이에서든 같은 10% 움직임을 같은 크기로 보여 줍니다. "
           "'4개 모두'는 네 지수 자료가 모두 있는 첫날(또는 보이는 구간 첫날)을 모두 100으로 맞춘 선입니다.</span></p>")
    decades = list(dict.fromkeys(e["d"][:3] + "0" for e in c["events"]))
    stick = ('<div class="t8-stick"><div class="t8-idxrow"><span>표에 보일 지수</span>' + _seg("idx", idx5, 4) + '</div><nav class="t8-jump" aria-label="연대">'
             + "".join(f'<a href="#t8-d{d}">{d}년대</a>' for d in decades) + '<a href="#t8-top">TOP 10</a><a href="#t8-over">겹쳐 보기</a></nav></div>')
    lists = []
    for d in decades:
        lis = []
        for e in [e for e in c["events"] if e["d"].startswith(d[:3])]:
            t = e["ko"]
            src_name, src_url = e["src"] or ("", "")
            lis.append(f'<li id="t8-e{e["n"]}" class="{"is-up" if e["up"] else "is-down"}"><div class="t8-when"><b>{e["n"]}</b><span>{_when(e)}</span></div>'
                       f'<div class="t8-body"><h3>{html.escape(t[0])}</h3><dl><dt>왜</dt><dd>{html.escape(t[1])}</dd><dt>무슨 일</dt><dd>{html.escape(t[2])}</dd></dl>'
                       + _mini(e) + f'<p class="t8-src"><button type="button" class="t8-show" data-n="{e["n"]}">그래프에서 보기 ↑</button>'
                       + (f'출처: <a href="{src_url}" target="_blank" rel="noopener nofollow">{html.escape(src_name)}</a>' if src_url else "")
                       + "</p></div></li>")
        lists.append(f'<h2 class="t8-dec" id="t8-d{d}">{d}년대</h2><ol class="t8-list">' + "".join(lis) + "</ol>")
    tops = []
    for i, (k, _, name) in enumerate(IDX):
        rows = c["top"].get(k) or []
        tops.append(f'<div class="t8-scroll" data-top="{i}"' + ("" if i == 0 else " hidden") + '><table class="t8-toptbl"><thead><tr><th>순위</th><th>날짜</th><th>하락</th><th>날짜</th><th>상승</th></tr></thead><tbody>'
                    + "".join(f'<tr><td>{j}</td><td>{_dot(r["fd"])}</td><td class="is-down">{_pct(r["f"])}</td><td>{_dot(r["rd"])}</td><td class="is-up">{_pct(r["r"])}</td></tr>'
                              for j, r in enumerate(rows, 1)) + "</tbody></table></div>")
    starts = " · ".join(f"{n} {_dot(c['starts'][k])}" for k, _, n in IDX if c["starts"].get(k))
    top = ('<section class="t8-more" id="t8-top"><h2>하루 최대 하락일·상승일 TOP 10</h2>' + _seg("topidx", names, 0) + "".join(tops)
           + f'<p class="t8-upd">하루 변동 = 그날 종가 ÷ 전 거래일 종가. 자료 시작: {starts}</p></section>')
    over = ('<section class="t8-more" id="t8-over"><h2>위기 겹쳐 보기</h2><p class="t8-upd">S&amp;P 500 · 0일 = 하락 직전 고점. 선은 그 고점에서 몇 % 아래인지입니다.</p>'
            '<div class="t8-chart"><span class="t8-tag">DATA</span><div id="t8-over-plot" class="ondo-chart"></div></div></section>')
    method = ('<section class="t8-more t8-text"><h2>계산 방법</h2><ul>'
              "<li><strong>내린 사건</strong>: 사건 기간 안에서 가장 낮은 종가를 저점으로, 사건 시작 12개월 전부터 그 저점까지 가장 높은 종가를 고점으로 봅니다. "
              "'걸린 기간'은 고점에서 저점까지, '고점 회복까지'는 저점 뒤 처음으로 고점 이상으로 마감한 날까지입니다. 끝 날짜가 없는 사건은 시작부터 6개월을 기간으로 봅니다.</li>"
              "<li><strong>오른 사건</strong>: 사건이 시작된 달의 가장 낮은 종가에서 사건 기간 안 가장 높은 종가까지입니다. 끝 날짜가 없는 사건은 12개월, 지금도 이어지는 사건은 오늘까지입니다.</li>"
              "<li>지수는 배당을 뺀 가격 지수라 실제 투자 수익과 다릅니다. 지수마다 자료가 시작된 날이 달라, 그 전 사건은 '이때 자료 없음'으로 둡니다.</li>"
              "<li>표의 퍼센트 칸에 마우스를 올리면 고점·저점 날짜가 보입니다.</li></ul></section>")
    src = (f'<div class="g-src"><p class="g-srch">데이터 출처</p><p>지수·환율: Yahoo Finance 일별 종가('
           + ", ".join(f'<a href="{YAHOO_PAGE.format(t=t.replace("^", "%5E"))}" target="_blank" rel="noopener nofollow">{t}</a>' for _, t, _ in IDX + [("", FX[1], "")])
           + ") · 사건 설명: 사건마다 적은 기관·언론 · 계산: ondo</p></div>")
    disc = '<p class="g-disc">이 페이지는 공개 데이터를 정리한 정보 제공용이며, 특정 지수·자산의 매수·매도를 권유하지 않습니다. 과거 움직임이 앞으로를 보장하지 않으며, 투자 판단과 책임은 본인에게 있습니다.</p>'
    data = {"names": names, "starts": {k: c["starts"].get(k) for k in [k for k, _, _ in IDX] + [FX[0]]},
            "weeks": {k: c["weeks"][k] for k in c["weeks"]},
            "events": [{"n": e["n"], "d": e["d"], "end": e["end"], "up": e["up"], "t": e["ko"][0]} for e in c["events"]],
            "keys": [k for k, _, _ in IDX], "fx": FX[0], "overlay": c["overlay"]}
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return ('<div class="t8">' + lede + now + ctrl + chart + key + stick + "".join(lists) + top + over + method + src + disc + "</div>"
            + f'<script type="application/json" id="t8-data">{blob}</script>'
            + SCRIPT.replace("<script>", '<script type="text/plain" id="t8-js">', 1) + RUNNER)


# 12-11 공개 화면 그래프가 빔: 워드프레스가 본문 스크립트의 &&를 &#038;&#038;로 바꿔 코드가 깨짐(올린 본문·공개 화면 대조로 확인).
# 사이트 머리글(o-head-js)과 같은 방식 - 코드는 실행 안 되는 text/plain에 두고, & 글자가 없는 작은 실행기가 되돌려 실행.
RUNNER = ("<script>(function(){var s=document.getElementById('t8-js');if(!s)return;var A=String.fromCharCode(38);"
          "(new Function(s.textContent.split(A+'#038;').join(A).split(A+'amp;').join(A)))();})();</script>")


SCRIPT = r"""<script>(function(){var R=document.querySelector('.t8');if(!R)return;
var A=String.fromCharCode(38),D=JSON.parse(document.getElementById('t8-data').textContent.split(A+'#038;').join(A).split(A+'amp;').join(A)),K=D.keys,E=D.events,mob=innerWidth<620;
var COL=['#18202c','#2bb3c0','#ff8a3d','#5c6575'],DASH=['solid','solid','solid','dash'],RED='#ec4a37',BLUE='#3d6dff',INK='#18202c',INK3='#5c6575';
var S={idx:4,unit:1,per:0,scale:0,ev:0,krw:false,hi:null};
function day(s){return Date.parse(s+'T00:00:00Z')/864e5;}
function iso(t){return new Date(t*864e5).toISOString().slice(0,10);}
var SER={};Object.keys(D.weeks).forEach(function(k){var w=D.weeks[k];if(!w||!w[0])return;var t0=day(w[0]),m={};w[1].forEach(function(v,i){if(v!=null)m[t0+7*i]=v;});SER[k]=m;});
var all=[];Object.keys(SER).forEach(function(k){Object.keys(SER[k]).forEach(function(t){all.push(+t);});});all=Array.from(new Set(all)).sort(function(a,b){return a-b;});
var LAST=all[all.length-1],COMMON=Math.max.apply(null,K.map(function(k){return day(D.starts[k]);}));
var FROM=day('1985-01-01');function grid(){var keep=[1e9,365.25*20,365.25*10,365.25*5][S.per],t=all.filter(function(x){return LAST-x<keep&&x>=FROM;});
 var u=S.hi?0:S.unit;if(u===0)return t;var out=[],last=null;t.forEach(function(x,i){var d=iso(x),key=u===1?d.slice(0,7):d.slice(0,4);if(key!==last&&i){out.push(t[i-1]);}last=key;});out.push(t[t.length-1]);return out;}
function val(k,t){var m=SER[k];if(!m)return null;for(var j=0;j<14;j+=7){if(m[t-j]!=null)return m[t-j];}return null;}
function draw(){var x=grid(),allIdx=S.idx===4,one=allIdx?null:S.idx,krw=S.krw&&S.idx===0,norm=allIdx||krw;
 var span=function(e){var a=day(e.d+'-01')-550,b=Math.min(day((e.end||iso(LAST).slice(0,7))+'-01')+550,LAST);return [a,b];};
 var vis=S.hi?(function(){var s=span(E.find(function(e){return e.n===S.hi;}));return x.filter(function(t){return t>=s[0]&&t<=s[1];});})():x;
 var base=Math.max(vis[0],allIdx?COMMON:vis[0]);
 var ks=allIdx?[0,1,2,3]:[one],Y={};
 ks.forEach(function(k){var key=K[k],b=null;for(var i=0;i<x.length;i++){if(x[i]>=base&&val(key,x[i])!=null){b=val(key,x[i]);break;}}
   Y[k]=x.map(function(t){var v=val(key,t);return v==null?null:(norm&&b?v/b*100:v);});});
 var hv='%{x|%Y.%m}  %{y:,.0f}<extra>%{fullData.name}</extra>',xs=x.map(iso);
 var tr=ks.map(function(k){return {type:'scatter',mode:'lines',x:xs,y:Y[k],connectgaps:false,name:krw?'달러로 본 S&P 500':D.names[k],line:{color:allIdx?COL[k]:INK,width:allIdx&&k?1.5:1.8,dash:allIdx?DASH[k]:'solid'},hovertemplate:hv};});
 if(krw){var b0=null;for(var i=0;i<x.length;i++){var a=val('spx',x[i]),f=val(D.fx,x[i]);if(a&&f&&x[i]>=base){b0=a*f;break;}}
   tr.push({type:'scatter',mode:'lines',x:xs,y:x.map(function(t){var a=val('spx',t),f=val(D.fx,t);return a&&f&&b0?a*f/b0*100:null;}),name:'원화로 본 S&P 500',line:{color:RED,width:1.6,dash:'dot'},hovertemplate:hv});}
 var bk=allIdx?0:one,st=day(D.starts[K[bk]]);
 var L=E.filter(function(e){return (S.ev===0||(S.ev===1)===e.up)&&day(e.d+'-01')>=x[0]&&day(e.d+'-01')>=st;});
 var yAt=function(d){var t=day(d+'-01'),j=x.findIndex(function(v){return v>=t;});var v=Y[bk][j<0?0:j];return v||Y[bk].find(function(v){return v;});};
 [true,false].forEach(function(up){var M=L.filter(function(e){return e.up===up;});tr.push({type:'scatter',mode:'markers+text',x:M.map(function(e){return e.d+'-01';}),y:(function(){var lt=-1e15,lz=0;return M.map(function(e){var t=day(e.d+'-01'),z=(t-lt<4e10&&!lz)?1:0;lt=t;lz=z;return yAt(e.d)*Math.pow(up?0.72:1.38,1+z*1.3);});})(),text:M.map(function(e){return String(e.n);}),
  textfont:{color:'#fff',size:mob?10:11},customdata:M.map(function(e){return e.n;}),hovertext:M.map(function(e){return e.t;}),hoverinfo:'text',marker:{size:mob?16:20,color:up?RED:BLUE,symbol:'square',line:{color:INK,width:2}},showlegend:false});});
 var shapes=L.filter(function(e){return e.end!==null;}).map(function(e){return {type:'rect',xref:'x',yref:'paper',x0:e.d+'-01',x1:(e.end||iso(LAST).slice(0,7))+'-01',y0:0,y1:1,fillcolor:e.up?RED:BLUE,opacity:S.hi===e.n?.18:.07,line:{width:0},layer:'below'};});
 var lay={height:mob?(norm?330:290):420,margin:{l:mob?40:52,r:12,t:norm&&!mob?44:36,b:norm&&mob?62:36},paper_bgcolor:'#fffdf7',plot_bgcolor:'#fffdf7',shapes:shapes,showlegend:norm,legend:{orientation:'h',x:mob?0:0.08,y:mob?-0.14:1.11,font:{size:mob?10.5:11.5}},
  xaxis:{showgrid:false,linecolor:INK,linewidth:2,tickformat:'%Y'},yaxis:{type:S.scale?'linear':'log',tickvals:(S.scale||S.hi)?null:[10,20,50,100,200,500,1000,2000,5000,10000,20000,50000,100000],title:norm?{text:allIdx?'네 지수가 다 있는 첫날 = 100':'보이는 구간 시작 = 100',font:{size:11}}:null,gridcolor:'#e3dccb',griddash:'dot',tickformat:',.2~f',zeroline:false},
  font:{family:'Pretendard, sans-serif',color:INK3,size:mob?11:12},hoverlabel:{bgcolor:INK,font:{color:'#fff'}}};
 if(S.hi){var s=span(E.find(function(e){return e.n===S.hi;}));lay.xaxis.range=[iso(s[0]),iso(s[1])];lay.xaxis.tickformat='%Y.%m';}
 Plotly.react('t8-plot',tr,lay,{displayModeBar:false,responsive:true});
 R.querySelectorAll('.t8-list li').forEach(function(li){var e=E.find(function(e){return 't8-e'+e.n===li.id;});li.hidden=!(S.ev===0||(S.ev===1)===e.up);});
 R.querySelectorAll('.t8-mini tbody tr').forEach(function(r){r.hidden=!allIdx&&+r.dataset.i!==one;});
 R.querySelectorAll('.t8-seg[data-k="idx"] button').forEach(function(b){+b.dataset.i===S.idx?b.setAttribute('aria-pressed','true'):b.removeAttribute('aria-pressed');});
 R.querySelector('.t8-krw').hidden=S.idx!==0;}
function over(){Plotly.newPlot('t8-over-plot',D.overlay.map(function(o,k){return {type:'scatter',mode:'lines',x:o.pts.map(function(p){return p[0];}),y:o.pts.map(function(p){return p[1];}),name:o.name,
  line:{width:k===D.overlay.length-1?2.6:1.6,color:[BLUE,'#2bb3c0','#f4c44e','#ff8a3d',RED][k%5]},hovertemplate:o.name+' · %{x}일 %{y:.1f}%<extra></extra>'};}),
 {height:mob?300:360,margin:{l:44,r:12,t:mob?80:52,b:40},paper_bgcolor:'#fffdf7',plot_bgcolor:'#fffdf7',legend:{orientation:'h',x:mob?0:0.1,y:mob?1.36:1.16},font:{family:'Pretendard, sans-serif',color:INK3,size:12},
  xaxis:{title:{text:'고점부터 지난 날',font:{size:12}},showgrid:false,linecolor:INK,linewidth:2},yaxis:{ticksuffix:'%',gridcolor:'#e3dccb',griddash:'dot',tickformat:',.2~f',zeroline:true,zerolinecolor:INK}},{displayModeBar:false,responsive:true});}
function go(){draw();over();
 var pick=function(n){R.querySelectorAll('.t8-list li').forEach(function(li){li.classList.toggle('is-on',li.id==='t8-e'+n);});var li=document.getElementById('t8-e'+n);if(li)li.scrollIntoView({behavior:'smooth',block:'center'});};
 document.getElementById('t8-plot').on('plotly_click',function(ev){var p=ev.points[0];if(p.customdata)pick(p.customdata);});
 R.querySelectorAll('.t8-show').forEach(function(b){b.onclick=function(){S.hi=+b.dataset.n;draw();document.getElementById('t8-chartbox').scrollIntoView({behavior:'smooth',block:'center'});};});
 R.querySelectorAll('.t8-seg button').forEach(function(b){b.onclick=function(){var g=b.parentNode;g.querySelectorAll('button').forEach(function(x){x.removeAttribute('aria-pressed');});b.setAttribute('aria-pressed','true');
  var k=g.dataset.k;if(k==='topidx'){R.querySelectorAll('[data-top]').forEach(function(t){t.hidden=+t.dataset.top!==+b.dataset.i;});return;}if(k in S){S[k]=+b.dataset.i;S.hi=null;draw();}};});
 document.getElementById('t8-krw').onchange=function(ev){S.krw=ev.target.checked;draw();};}
if(window.Plotly)go();else{var s=document.getElementById('ondo-plotly');if(!s){s=document.createElement('script');s.id='ondo-plotly';s.src='https://cdn.plot.ly/plotly-2.34.0.min.js';document.head.appendChild(s);}s.addEventListener('load',go);}
})();</script>"""


NEWS_Q = ["코스피 폭락 after:2026-06-22 before:2026-06-25", "코스피 급락 after:2026-07-12 before:2026-07-15",
          "코스피 폭락 after:2026-07-27 before:2026-07-30", "코스피 급등 after:2026-07-30 before:2026-08-02",
          "코스피 급락 after:2026-03-03 before:2026-03-06", "코스피 사상 최고 after:2026-06-19 before:2026-06-24",
          "닛케이 급락 after:2026-06-24 before:2026-07-31", "코스피 하락 원인 after:2026-11-01"]


def news():
    """12-11 2026 큰 움직임(코스피 −44%·하루 ±10%대)에 사건 줄이 없음 - 원인을 뉴스 제목으로 먼저 확인(추측으로 안 씀)."""
    from topic_engine import google_news
    for q in NEWS_Q:
        for it in google_news(q, 8):
            print(f"[뉴스] {q.split(' after')[0]} | {it['date'][:16]} | {it['source']} | {it['title']}")


def gnews_url(link, session=None):
    """구글 뉴스 돌림 주소 → 실제 기사 주소(12-11 직접 만듦 - 외부 패키지 설치 안 함, requests만).
    ① 기사 화면에서 서명(data-n-a-sg)·시각(data-n-a-ts)을 읽고 ② 구글 뉴스 batchexecute에 물어 원래 주소를 받음."""
    import re, requests, urllib.parse as up
    s = session or requests
    m = re.search(r"/articles/([^?/]+)", link or "")
    if not m:
        return None
    aid = m.group(1)
    ua = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36"}
    for base in ("https://news.google.com/articles/", "https://news.google.com/rss/articles/"):
        r = s.get(base + aid, headers=ua, timeout=15)
        sg, ts = re.search(r'data-n-a-sg="([^"]+)"', r.text), re.search(r'data-n-a-ts="([^"]+)"', r.text)
        if sg and ts:
            break
    else:
        return None
    req = [[["Fbv4je", '["garturlreq",[["X","X",["X","X"],null,null,1,1,"US:en",null,1,null,null,null,null,null,0,1],'
             '"X","X",1,[1,1,1],1,1,null,0,0,null,0],"%s",%s,"%s"]' % (aid, ts.group(1), sg.group(1))]]]
    r = s.post("https://news.google.com/_/DotsSplashUi/data/batchexecute", headers=dict(ua, **{"content-type": "application/x-www-form-urlencoded;charset=UTF-8"}),
               data="f.req=" + up.quote(json.dumps(req)), timeout=15)
    try:
        body = json.loads(r.text.split("\n\n")[1])
        return json.loads(body[0][2])[1]
    except Exception:
        return None


def find_src():
    """12-11 2026 사건 출처: 구글 뉴스 제목 → gnews_url로 실제 기사 주소 → 열어서 제목 확인(검색 엔진 ddg·bing은 실행 환경에서 0건)."""
    import re, requests, html as H
    from topic_engine import google_news
    ua = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36"}
    for q in NEWS_Q[:5]:
        for it in google_news(q, 6):
            try:
                u = gnews_url(it["url"])
            except Exception as e:
                u = None
                print("[src] 풀기 오류", type(e).__name__)
            if not u:
                print(f"[src] {q[:10]} | 풀기 실패 | {it['source']} | {it['title'][:60]}")
                continue
            try:
                t = requests.get(u, headers=ua, timeout=12)
                tt = re.search(r"<title[^>]*>(.*?)</title>", t.text, re.S | re.I)
                print(f"[src] {q[:10]} | {t.status_code} | {u} | {H.unescape(tt.group(1)).strip()[:90] if tt else ''}")
            except Exception as e:
                print(f"[src] {q[:10]} | 열기 실패 {type(e).__name__} | {u}")


def verify():
    """12-11 공개 화면에서 그래프 칸이 비어 보임 - 올린 본문·실제 화면에서 스크립트·자료가 살아 있는지 셈."""
    import re, requests
    import blog_engine as be
    j = requests.get(f"https://public-api.wordpress.com/rest/v1.1/sites/{be.WP_SITE_ID}/posts/slug:{SLUG}",
                     headers={"Authorization": f"Bearer {be.WP_OAUTH_TOKEN}"}, params={"context": "edit", "fields": "content"}, timeout=30).json()
    pub = requests.get(f"https://ondo99.com/{SLUG}/", headers={"User-Agent": "Mozilla/5.0"}, timeout=30).text
    mine = open(os.path.join(ROOT, "lab", "t8_timeline.html"), encoding="utf-8").read()
    for name, h in (("내 파일", mine), ("올린 본문", j.get("content") or ""), ("공개 화면", pub)):
        m = re.search(r'<script[^>]*id="t8-data"[^>]*>(.*?)</script>', h, re.S)
        ok = "없음"
        if m:
            try:
                json.loads(html.unescape(m.group(1)) if "&quot;" in m.group(1) else m.group(1)); ok = "JSON 읽힘" + (" (이스케이프됨)" if "&quot;" in m.group(1) else "")
            except Exception as e:
                ok = f"JSON 깨짐 {type(e).__name__}: {m.group(1)[:120]!r}"
        nplot = h.count('id="t8-plot"')
        print(f"[verify] {name}: script {h.count('<script')} | t8-plot {nplot} | plotly {h.count('plot.ly')} | 자료 {ok}")
    i = pub.find("t8-data"); print("[verify] 공개 화면 자료 앞:", repr(pub[max(0, i - 200):i + 200]))
    def code(h):
        m = re.search(r'<script>(\s*\(function\(\)\{.*?|[^<]*?t8-plot.*?)</script>', h, re.S)
        return m.group(1) if m else ""
    a, b = code(mine), code(pub)
    i = next((n for n, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    print(f"[verify] 스크립트 길이 내 {len(a)} / 공개 {len(b)} | 처음 다른 곳 {i}: 내 {a[max(0,i-80):i+80]!r} | 공개 {b[max(0,i-80):i+80]!r}")


def main(mode="preview"):
    if mode == "verify":
        verify()
        return 0
    if mode == "news":
        news()
        return 0
    if mode == "src":
        find_src()
        return 0
    if mode == "local":      # 받은 자료(lab/t8_timeline.json)로 페이지만 다시 만듦 - 인터넷 없이
        c = json.load(open(os.path.join(ROOT, "lab", "t8_timeline.json"), encoding="utf-8"))
    else:
        c = compute(collect())
        json.dump(c, open(os.path.join(ROOT, "lab", "t8_timeline.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    page_html = build_html(c)
    open(os.path.join(ROOT, "lab", "t8_timeline.html"), "w", encoding="utf-8").write(page_html)
    print("자료 시작:", c["starts"], "| 지금:", {k: v["dd"] for k, v in c["now"].items()}, "| 크기", len(page_html))
    for d, tried in (c.get("src_status") or {}).items():
        print("출처", d, tried)
    print("대조:", json.dumps(c.get("cross"), ensure_ascii=False))
    if mode not in ("draft", "publish"):
        return 0
    from site_pages.upload import upsert_page, refresh_page
    page = {"slug": SLUG, "title": TITLE, "html": page_html}
    ok, msg = upsert_page(page, mode)
    if not ok and "이미 있어 건드리지 않음" in msg:
        ok, msg = refresh_page(page)
    print(("✅ " if ok else "❌ ") + msg)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(*(sys.argv[1:2] or ["preview"])))
