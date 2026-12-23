"""S2 살아 있는 글 '최신 숫자' 칸 자료 (12-17 사용자 확인: 자리 A 본문 첫 섹션 위, 휴대폰 2줄 + 나머지 보기, 배당수익률 줄 넣음).

- 본문은 쓴 날 숫자 그대로 두고, 칸 안 숫자만 매일 아침 온도판 갱신 때 함께 계산한다.
- 칸을 그릴 글 = lab/living.json "posts"(한국어 글번호 → 영어판 글번호 또는 null). 여기 없는 글(기록·시리즈·뉴스형)은 칸 없음.
- '글 쓴 날' 값 = 그 글 공개본을 만든 실행 기록(lab/recheck/글번호.json의 log → logs/)의 사실 자료 그대로(본문 표와 같은 값).
- '지금' 값 = 줄마다 글 쓴 날 값을 다시 만들어 내는 기준(가격만 / 배당 재투자)을 찾아 그 기준으로 오늘 다시 잰 값(12-17: 873은 이름표와 실제 계산이 달랐음).
  어느 기준으로도 안 맞으면 그 줄의 글 쓴 날 값은 안 보여 줌.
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
        ret = re.search(r"기간별 (?:가격 )?수익률\(([^)]*)\)[^\n]*?1년 ([+-]?\d+\.\d+)%", b)
        aum = g(r"순자산\(규모\): (?:약 )?([^\n(]+)")
        tick[t] = {"basis": "price" if (ret and "배당 제외" in ret.group(1)) else "total",
                   "chg1y": f"{_num(ret.group(2)):+.2f}%" if ret else None,
                   "mdd": (g(r"최대 낙폭\(최근 5년[^:\n]*: (-?\d+\.\d+%)")),
                   "fee": g(r"운용보수\(연\): (\d+\.\d+%)"),
                   "aum": aum.strip() if aum else None,
                   "yield": g(r"최근 배당수익률[^:\n]*: (\d+\.\d+%)"),
                   "chg5y": None}
    sp = re.search(r"\[같은 기간 비교[^\]]*\(약 (\d+\.\d)년\)[^\]]*\]\n((?:- [^\n]*\n?)+)", facts)
    span = re.search(r"\[같은 기간 비교[^\]]*?(\d{4}-\d{2}-\d{2})~(\d{4}-\d{2}-\d{2})", facts)
    if sp and abs(float(sp.group(1)) - 5.0) < 0.15:            # 5년에 가까울 때만 '5년' 줄에 넣음
        for t in tick:
            tick[t]["span5y"] = list(span.groups()) if span else None
        for t, v in re.findall(r"- ([A-Z0-9.^=-]{1,12}): 이 기간 (?:가격 변화|수익률\(분배금 재투자\)) ([+-]?\d+\.\d)%", sp.group(2)):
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


TOL = {"chg1y": 0.3, "chg5y": 0.3, "mdd": 0.3}    # 글 쓴 날 값과 '같은 계산'으로 볼 차이(%p). 5년은 글의 같은 기간 그대로 다시 잼


def is_kr(t):
    return bool(re.match(r"^[0-9][0-9A-Z]{5}(\.K[SQ])?$", t))


def fetch_closes(t):
    """기준별 종가. 국내 = FDR(분배금 반영 수정주가 - 12-08 확인) 하나, 해외 = 야후 가격만·배당 재투자 둘."""
    if is_kr(t):
        from ondo import kr_prices
        return {"total": kr_prices.load(t.split(".")[0])["Close"]}
    import yfinance as yf
    tk = yf.Ticker(t)
    return {"price": tk.history(period="6y", auto_adjust=False)["Close"], "total": tk.history(period="6y", auto_adjust=True)["Close"]}


def _cut(close, day):
    import pandas as pd
    idx = close.index.tz_localize(None) if getattr(close.index, "tz", None) else close.index
    return close[idx <= pd.Timestamp(day)]


def match_basis(closes, wrote_date, wrote, declared):
    """줄마다 글 쓴 날 값을 다시 만들어 내는 기준을 고름(L34 - 12-17 873: 낙폭은 가격만, 5년은 배당 재투자로 맞음).
    어느 기준으로도 안 맞으면 그 줄의 '글 쓴 날' 값은 안 보여 줌(다른 계산의 두 숫자를 나란히 두지 않음)."""
    out, drop = {}, []
    backs = {b: (price_rows(_cut(c, wrote_date)) or {}) for b, c in closes.items()}
    if wrote.get("span5y"):              # 5년 값은 글의 '같은 기간'(정확한 시작~끝)으로 다시 잼
        for b, c in closes.items():
            a, z = _cut(c, wrote["span5y"][1]), None
            idx = a.index.tz_localize(None) if getattr(a.index, "tz", None) else a.index
            z = a[idx >= __import__("pandas").Timestamp(wrote["span5y"][0])]
            if len(z) > 1:
                backs[b]["chg5y"] = f"{(float(z.iloc[-1]) / float(z.iloc[0]) - 1) * 100:+.1f}%"
    for k in ("chg1y", "chg5y", "mdd"):
        wv = wrote.get(k)
        dflt = declared if declared in closes else next(iter(closes))
        if not wv:
            out[k] = dflt
            continue
        diffs = {b: abs(_num(backs[b][k].rstrip("%")) - _num(wv.rstrip("%"))) for b in closes if backs[b].get(k)}
        best = min(diffs, key=diffs.get) if diffs else None
        print(f"   기준 확인 {k}: 사실 자료 {wv} / 다시 잼 " + ", ".join(f"{b} {backs[b].get(k)}" for b in closes))
        if best is not None and diffs[best] <= TOL[k]:
            out[k] = best
        else:
            out[k] = dflt
            drop.append(k)
    return out, drop


def now_for(t, closes, bases):
    from ondo.etf.data import get_etf_real_data
    p = {}
    for k in ("chg1y", "chg5y", "mdd"):
        r = price_rows(closes[bases[k]])
        if not r:
            raise ValueError("가격 자료 부족")
        p[k] = r[k]
        p["as_of"] = r["as_of"]
    d = get_etf_real_data(t, None, None) or {}
    fee = d.get("expense_ratio")
    p.update({"fee": fee if fee and fee.endswith("%") else None,
              "aum": (d.get("aum_str") or "").replace("약 ", "") or None,
              "yield": d.get("yield") if d.get("yield") not in (None, "0.00%") else None})
    return p


BASIS_TXT = {"price": ("배당 빼고 가격만", "price only, no dividends"), "total": ("배당 재투자", "dividends reinvested")}


def payload(pid, wrote, now, updated, status, bases=None, drops=None):
    tk = list(wrote["tickers"])
    bases, drops = bases or {}, drops or {}
    rows, by = [], {}
    for k, ko, en, m, sign in ROWS:
        w = [None if k in drops.get(t, []) else wrote["tickers"][t].get(k) for t in tk]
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
        if k in ("chg1y", "chg5y", "mdd") and bases.get(k):
            by.setdefault(bases[k], []).append((ko, en))
        rows.append(r)
    if all(is_kr(t) for t in tk):
        src = ("FinanceDataReader(분배금 반영 수정주가)", "FinanceDataReader (adjusted for distributions)")
    elif len(by) <= 1:
        b = next(iter(by), "total")
        src = (f"Yahoo Finance({BASIS_TXT[b][0]})", f"Yahoo Finance ({BASIS_TXT[b][1]})")
    else:                                 # 줄마다 기준이 다르면 줄 이름으로 밝힘
        src = ("Yahoo Finance(" + ", ".join("·".join(x[0] for x in v) + " " + BASIS_TXT[b][0] for b, v in by.items()) + ")",
               "Yahoo Finance (" + "; ".join(", ".join(x[1] for x in v) + ": " + BASIS_TXT[b][1] for b, v in by.items()) + ")")
    fee_src = ("운용보수·순자산·배당: 네이버 증권", "Fee, net assets, dividends: Naver Finance") if all(is_kr(t) for t in tk) else \
              ("운용보수·순자산·배당: Yahoo Finance", "Fee, net assets, dividends: Yahoo Finance")
    return {"post": pid, "wrote": wrote["date"], "updated": updated, "status": status, "tickers": tk,
            "src": src[0] + " · " + fee_src[0], "srcEn": src[1] + " · " + fee_src[1], "rows": rows}


def collect(today):
    """온도판 아침 갱신 때 부름. 글마다 '지금' 값을 재고, 못 재면 마지막 값 + stale."""
    conf = load()
    out, cache = {}, {}
    for pid, en_id in (conf.get("posts") or {}).items():
        wrote = wrote_for(pid)
        if not wrote or not wrote["tickers"] or not wrote["date"]:
            continue
        now, ok, bases, drops = {}, True, {}, {}
        for t, w in wrote["tickers"].items():
            try:
                if t not in cache:
                    cache[t] = fetch_closes(t)
                print(f"  {pid} {t}")
                b, drops[t] = match_basis(cache[t], wrote["date"], w, w["basis"])
                for k, v in b.items():
                    bases.setdefault(k, v)
                    if bases[k] != v and k not in drops[t]:   # 종목끼리 기준이 갈리면 그 종목의 글 쓴 날 값은 뺌
                        drops[t].append(k)
                now[t] = now_for(t, cache[t], {k: (bases[k] if bases[k] in cache[t] else v) for k, v in b.items()})
            except Exception as e:
                print(f"ℹ️ 최신 숫자 {pid} {t}: 못 잼({type(e).__name__}: {str(e)[:80]})")
                ok = False
        last = (conf.get("last") or {}).get(pid)
        if ok:
            p = payload(pid, wrote, now, today, "ok", bases, drops)
            conf.setdefault("last", {})[pid] = {"now": now, "updated": today, "bases": bases, "drops": drops}
        elif last:
            p = payload(pid, wrote, last["now"], last["updated"], "stale", last.get("bases"), last.get("drops"))
        else:
            p = payload(pid, wrote, {}, today, "stale")
        out[str(pid)] = p
        if en_id:
            out[str(en_id)] = p
        print(f"최신 숫자 {pid}: {p['status']} · 줄 {len(p['rows'])}개 · 기준 {bases} · 뺀 글 쓴 날 값 {drops}")
    with open(CONF, "w", encoding="utf-8") as f:
        json.dump(conf, f, ensure_ascii=False, indent=1)
    return out


def div(data, updated):
    """온도판 페이지에 넣을 숨은 div(글 화면 JS가 읽음)."""
    if not data:
        return ""
    j = json.dumps({"updated": updated, "posts": data}, ensure_ascii=False)
    return f'<div id="ondo-living-data" hidden data-json="{html.escape(j, quote=True)}"></div>'

