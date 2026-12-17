"""S2 살아 있는 글 '최신 숫자' 칸 자료 (12-17 사용자 확인: 자리 A 본문 첫 섹션 위, 휴대폰 2줄 + 나머지 보기, 배당수익률 줄 넣음).

- 본문은 쓴 날 숫자 그대로 두고, 칸 안 숫자만 매일 아침 온도판 갱신 때 함께 계산한다.
- 칸을 그릴 글 = lab/living.json "posts"(한국어 글번호 → 영어판 글번호 또는 null). 여기 없는 글(기록·시리즈·뉴스형)은 칸 없음.
- '글 쓴 날' 값 = 그 글 공개본을 만든 실행 기록(lab/recheck/글번호.json의 log → logs/)의 사실 자료 그대로(본문 표와 같은 값).
- '지금' 값 = 같은 기준(사실 자료 이름표의 '배당 제외' / '배당 재투자')으로 오늘 다시 잰 값. 기준이 섞이지 않게.
- 못 잰 날은 status 'stale'(화면은 숫자를 감춤 - 12-12 자료 원칙). 마지막으로 잘 잰 값·날짜는 lab/living.json "last"에 남김.
- 자료는 온도판 페이지 안 숨은 div(id="ondo-living-data")로 실어 보냄 - 글 화면이 이미 온도판 페이지를 읽으므로 요청이 늘지 않음.
"""
import glob
import html
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONF = os.path.join(ROOT, "lab", "living.json")

ROWS = [  # (키, 한국어, 영어, 휴대폰 첫 화면, 부호 색)
    ("chg1y", "가격 변화 1년", "Price change, 1Y", 1, 1),
    ("chg5y", "가격 변화 5년", "Price change, 5Y", 0, 1),
    ("mdd", "최대 낙폭(5년)", "Max drawdown, 5Y", 1, -1),
    ("fee", "운용보수(연)", "Expense ratio", 0, 0),
    ("aum", "순자산", "Net assets", 0, 0),
    ("yield", "배당수익률(1년)", "Dividend yield, 1Y", 0, 0),
]


def load():
    try:
        return json.load(open(CONF, encoding="utf-8"))
    except Exception:
        return {"posts": {}, "last": {}}


def _num(s):
    return float(s.replace("−", "-").replace(",", ""))


def parse_facts(facts):
    """실행 기록의 사실 자료에서 종목별 '글 쓴 날' 값. 없는 값은 None(지어내지 않음)."""
    m = re.search(r"(\d{4})년 (\d{1,2})월 (\d{1,2})일 기준", facts)
    date = f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}" if m else None
    blocks = re.split(r"\n\[([A-Z0-9.^=-]{1,12}) - [^\]\n]*\]\n", "\n" + facts)
    tick = {}
    for i in range(1, len(blocks) - 1, 2):
        t, b = blocks[i], blocks[i + 1].split("\n\n[")[0]
        g = lambda p: (re.search(p, b) or [None, None])[1]
        ret = re.search(r"기간별 가격 수익률\(([^)]*)\)[^\n]*?1년 ([+-]?\d+\.\d+)%", b)
        aum = g(r"순자산\(규모\): (?:약 )?([^\n(]+)")
        tick[t] = {"basis": "price" if (ret and "배당 제외" in ret.group(1)) else "total",
                   "chg1y": f"{_num(ret.group(2)):+.2f}%" if ret else None,
                   "mdd": (g(r"최대 낙폭\(최근 5년[^:\n]*: (-?\d+\.\d+%)")),
                   "fee": g(r"운용보수\(연\): (\d+\.\d+%)"),
                   "aum": aum.strip() if aum else None,
                   "yield": g(r"최근 배당수익률[^:\n]*: (\d+\.\d+%)"),
                   "chg5y": None}
    sp = re.search(r"\[같은 기간 비교[^\]]*\(약 (\d+\.\d)년\)[^\]]*\]\n((?:- [^\n]*\n?)+)", facts)
    if sp and abs(float(sp.group(1)) - 5.0) < 0.15:            # 5년에 가까울 때만 '5년' 줄에 넣음
        for t, v in re.findall(r"- ([A-Z0-9.^=-]{1,12}): 이 기간 가격 변화 ([+-]?\d+\.\d)%", sp.group(2)):
            if t in tick:
                tick[t]["chg5y"] = f"{_num(v):+.1f}%"
    return {"date": date, "tickers": tick}


def wrote_for(pid):
    """lab/recheck/글번호.json의 log(공개본을 만든 실행) → 사실 자료 → '글 쓴 날' 값."""
    try:
        log = json.load(open(os.path.join(ROOT, "lab", "recheck", f"{pid}.json"), encoding="utf-8"))["log"]
        f = sorted(glob.glob(os.path.join(ROOT, "logs", "*", log)))[-1]
        return parse_facts(json.load(open(f, encoding="utf-8"))["facts"])
    except Exception as e:
        print(f"ℹ️ 최신 숫자 {pid}: 글 쓴 날 자료 못 찾음({type(e).__name__})")
        return None


def aum_en(s):
    """'1조 7,357억 달러' → '$1.74T', '4,638억 달러' → '$464B', '20조 2,350억 원' → '₩20.2T'."""
    if not s:
        return None
    m = re.match(r"(?:약 )?(?:(\d+)조\s*)?(?:([\d,]+)억\s*)?(달러|원)", s.strip())
    if not m or not (m.group(1) or m.group(2)):
        return None
    v = int(m.group(1) or 0) * 1e12 + int((m.group(2) or "0").replace(",", "")) * 1e8
    cur = "$" if m.group(3) == "달러" else "₩"
    return f"{cur}{v / 1e12:.2f}T" if v >= 1e12 else f"{cur}{v / 1e9:,.0f}B"


def price_rows(close):
    """종가(날짜 순) → 1년·5년 가격 변화, 5년 최대 낙폭. 기간이 모자라면 None."""
    import pandas as pd
    close = close.dropna()
    if len(close) < 30:
        return None
    last_day, last = close.index[-1], float(close.iloc[-1])

    def chg(years):
        start = last_day - pd.DateOffset(years=years)
        if close.index[0] > start + pd.Timedelta(days=7):
            return None
        base = float(close[close.index <= start].iloc[-1]) if (close.index <= start).any() else float(close.iloc[0])
        return (last / base - 1) * 100
    win = close[close.index > last_day - pd.DateOffset(years=5)]
    mdd = (win / win.cummax() - 1).min() * 100
    c1, c5 = chg(1), chg(5)
    return {"chg1y": f"{c1:+.2f}%" if c1 is not None else None,
            "chg5y": f"{c5:+.1f}%" if c5 is not None else None,
            "mdd": f"{mdd:.2f}%", "as_of": f"{last_day:%Y-%m-%d}"}


def fetch_close(t, basis):
    if re.match(r"^[0-9A-Z]{6}(\.K[SQ])?$", t) and t[:1].isdigit():
        import FinanceDataReader as fdr          # 국내: 글을 쓸 때와 같은 FDR(분배금 반영 수정주가 - 12-08 확인)
        return fdr.DataReader(t.split(".")[0])["Close"]
    import yfinance as yf
    h = yf.Ticker(t).history(period="6y", auto_adjust=(basis != "price"))
    return h["Close"]


def now_for(t, basis, wrote_date=None, wrote=None):
    from ondo.etf.data import get_etf_real_data
    close = fetch_close(t, basis)
    p = price_rows(close)
    if not p:
        raise ValueError("가격 자료 부족")
    if wrote_date and wrote:             # 기준 확인(L34): 같은 계산을 글 쓴 날까지 자른 종가로 → 사실 자료 값과 나란히 기록에
        import pandas as pd
        cut = close[close.index.tz_localize(None) <= pd.Timestamp(wrote_date)] if getattr(close.index, "tz", None) else close[close.index <= pd.Timestamp(wrote_date)]
        back = price_rows(cut) or {}
        print(f"   기준 확인 {t}({basis}) 글 쓴 날 다시 잼 1년 {back.get('chg1y')}·5년 {back.get('chg5y')}·낙폭 {back.get('mdd')}"
              f" / 사실 자료 {wrote.get('chg1y')}·{wrote.get('chg5y')}·{wrote.get('mdd')}")
    d = get_etf_real_data(t, None, None) or {}
    fee = d.get("expense_ratio")
    p.update({"fee": fee if fee and fee.endswith("%") else None,
              "aum": (d.get("aum_str") or "").replace("약 ", "") or None,
              "yield": d.get("yield") if d.get("yield") not in (None, "0.00%") else None})
    return p


def payload(pid, wrote, now, updated, status):
    tk = list(wrote["tickers"])
    basis = wrote["tickers"][tk[0]]["basis"] if tk else "total"
    kr = all(t[:1].isdigit() for t in tk)
    rows = []
    for k, ko, en, m, sign in ROWS:
        w = [wrote["tickers"][t].get(k) for t in tk]
        n = [(now.get(t) or {}).get(k) for t in tk]
        if not any(w) and not any(n):
            continue
        r = {"k": k, "ko": ko, "en": en, "now": n, "wrote": w}
        if m:
            r["m"] = 1
        if sign:
            r["sign"] = sign
        if k == "aum":
            r["nowEn"], r["wroteEn"] = [aum_en(x) for x in n], [aum_en(x) for x in w]
        rows.append(r)
    src = ("FinanceDataReader(분배금 반영 수정주가)·네이버 증권", "FinanceDataReader (adjusted for distributions) · Naver Finance") if kr else \
          (("Yahoo Finance(배당 빼고 가격만)", "Yahoo Finance (price only, no dividends)") if basis == "price"
           else ("Yahoo Finance(배당 재투자 기준)", "Yahoo Finance (dividends reinvested)"))
    return {"post": pid, "wrote": wrote["date"], "updated": updated, "status": status, "tickers": tk,
            "src": src[0], "srcEn": src[1], "rows": rows}


def collect(today):
    """온도판 아침 갱신 때 부름. 글마다 '지금' 값을 재고, 못 재면 마지막 값 + stale."""
    conf = load()
    out, cache = {}, {}
    for pid, en_id in (conf.get("posts") or {}).items():
        wrote = wrote_for(pid)
        if not wrote or not wrote["tickers"] or not wrote["date"]:
            continue
        now, ok = {}, True
        for t, w in wrote["tickers"].items():
            try:
                key = (t, w["basis"])
                if key not in cache:
                    cache[key] = now_for(t, w["basis"], wrote["date"], w)
                now[t] = cache[key]
            except Exception as e:
                print(f"ℹ️ 최신 숫자 {pid} {t}: 못 잼({type(e).__name__}: {str(e)[:80]})")
                ok = False
        last = (conf.get("last") or {}).get(pid)
        if ok:
            p = payload(pid, wrote, now, today, "ok")
            conf.setdefault("last", {})[pid] = {"now": now, "updated": today}
        elif last:
            p = payload(pid, wrote, last["now"], last["updated"], "stale")
        else:
            p = payload(pid, wrote, {}, today, "stale")
        out[str(pid)] = p
        if en_id:
            out[str(en_id)] = p
        print(f"최신 숫자 {pid}: {p['status']} · 줄 {len(p['rows'])}개 · 종목 {','.join(p['tickers'])}")
    with open(CONF, "w", encoding="utf-8") as f:
        json.dump(conf, f, ensure_ascii=False, indent=1)
    return out


def div(data, updated):
    """온도판 페이지에 넣을 숨은 div(글 화면 JS가 읽음)."""
    if not data:
        return ""
    j = json.dumps({"updated": updated, "posts": data}, ensure_ascii=False)
    return f'<div id="ondo-living-data" hidden data-json="{html.escape(j, quote=True)}"></div>'

