"""12-08 국내 ETF 가격 기준 확인: 우리 자료(fdr)의 종가가 분배금 반영(수정)인지 원주가인지
야후 원주가(auto_adjust=False)·배당 반영(auto_adjust=True)과 같은 날끼리 비교. site_pages=kr-adjust:498400,069500"""


def audit(codes):
    """공개 글에 나온 국내 ETF: 같은 시작일로 우리 자료·야후 재투자·가격만 비교 + 우리 자료에 빠진 분배금. site_pages=kr-adjust:audit,코드들"""
    import FinanceDataReader as fdr
    import pandas as pd
    import yfinance as yf
    from ondo import kr_prices
    for c in codes:
        try:
            t = yf.Ticker(f"{c}.KS")
            raw, adj, dv = t.history(period="5y", auto_adjust=False)["Close"], t.history(period="5y")["Close"], t.dividends
            for x in (raw, adj, dv):
                x.index = x.index.tz_localize(None).normalize()
            f = fdr.DataReader(c)["Close"]
            df = pd.DataFrame({"우리": f, "야후재투자": adj, "가격만": raw}).dropna()
            tot = (df.iloc[-1] / df.iloc[0] - 1) * 100
            miss = kr_prices.missing_dividends(f, raw, dv[dv.index >= df.index[0]])
            print(f"[{c}] {df.index[0].date()}~ " + " · ".join(f"{k} {v:+.1f}%" for k, v in tot.items())
                  + f" · 분배 {len(dv[dv.index >= df.index[0]])}번 중 빠짐 {len(miss)}: "
                  + ", ".join(f"{d} {v:,.0f}원({w:.2f}%)" for d, v, w in miss[-6:]))
        except Exception as e:
            print(f"[{c}] 확인 못 함: {type(e).__name__} {str(e)[:80]}")
    return 0


def returns_at(close, day):
    """글 기준일의 기간별 수익률: 옛 방식(거래일 수) / 달력 방식 / 연평균(옛·달력). 12-23 공개 글 다시 재기용."""
    import pandas as pd
    from ondo import kr_prices
    c = close[close.index <= pd.Timestamp(day)].dropna()
    old = {n: (c.iloc[-1] / c.iloc[-d - 1] - 1) * 100 if len(c) > d else None for n, d in (("1개월", 20), ("3개월", 60), ("6개월", 120), ("1년", 250))}
    new = {n: kr_prices.change(c, m) for n, m in (("1개월", 1), ("3개월", 3), ("6개월", 6), ("1년", 12))}
    o5, n5 = c.tail(1250), kr_prices.last_years(c)
    yrs = max((n5.index[-1] - n5.index[0]).days / 365.25, 0.01)
    old["연평균"] = ((o5.iloc[-1] / o5.iloc[0]) ** (250 / len(o5)) - 1) * 100 if len(o5) >= 250 else None
    new["연평균"] = ((n5.iloc[-1] / n5.iloc[0]) ** (1 / yrs) - 1) * 100 if yrs >= 0.98 else None
    return str(c.index[-1].date()), old, new


def main(codes):
    import FinanceDataReader as fdr
    import yfinance as yf
    if codes and codes[0] == "audit":
        return audit(codes[1:])
    if codes and codes[0] == "returns":      # kr-adjust:returns,395160@2026-12-01,...
        from ondo import kr_prices
        for x in codes[1:]:
            c, day = x.split("@")
            d, old, new = returns_at(kr_prices.load(c)["Close"], day)
            print(f"[{c}] {d} " + " · ".join(f"{k} {'-' if old[k] is None else f'{old[k]:+.2f}'} → {'-' if new[k] is None else f'{new[k]:+.2f}'}" for k in old))
        return 0
    for c in codes:
        f = fdr.DataReader(c)["Close"]
        raw = yf.Ticker(f"{c}.KS").history(period="5y", auto_adjust=False)["Close"]
        adj = yf.Ticker(f"{c}.KS").history(period="5y", auto_adjust=True)["Close"]
        raw.index, adj.index = raw.index.tz_localize(None).normalize(), adj.index.tz_localize(None).normalize()
        print(f"[{c}] fdr 첫날 {f.index[0].date()} {f.iloc[0]:,.0f} · 마지막 {f.index[-1].date()} {f.iloc[-1]:,.0f}")
        for d in list(f.index[::max(1, len(f) // 6)])[:7]:
            r = raw.get(d); a = adj.get(d)
            print(f"  {d.date()}: fdr {f[d]:,.0f} | 야후 원주가 {r if r is None else round(r)} | 야후 배당반영 {a if a is None else round(a)}")
    compare(codes)
    return 0


def _find(o, key):
    if isinstance(o, dict):
        if key in o:
            return o[key]
        o = list(o.values())
    for v in o if isinstance(o, list) else []:
        r = _find(v, key)
        if r is not None:
            return r
    return None


def price_only(series, label="가격만(분배금 뺌)"):
    """{이름: 종가} → 같은 기간 가격만(분배금 뺀) 변화·최대 낙폭·해마다. 한쪽만 분배금 기록이 있으면 '재투자 기준' 비교가 한쪽에 유리해짐(12-22 1658)."""
    import pandas as pd
    df = pd.DataFrame(series).dropna()
    out = [f"{label} 같은 기간 {df.index[0].date()}~{df.index[-1].date()}"]
    for n in df:
        c = df[n]
        yrs = {y: g.iloc[-1] / (c[c.index.year < y].iloc[-1] if (c.index.year < y).any() else g.iloc[0]) * 100 - 100 for y, g in c.groupby(c.index.year)}
        out.append(f"  {n}: {c.iloc[0]:,.0f} → {c.iloc[-1]:,.0f} = {c.iloc[-1] / c.iloc[0] * 100 - 100:+.1f}%, 최대 낙폭 {(c / c.cummax() - 1).min() * 100:.1f}%, 해마다 "
                   + ", ".join(f"{y} {v:+.1f}%" for y, v in yrs.items()))
    return out


def compare(codes):
    import requests
    import yfinance as yf
    series, adj = {}, {}
    for c in codes:
        t = yf.Ticker(f"{c}.KS")
        h = t.history(period="5y", auto_adjust=False)["Close"].dropna()
        h.index = h.index.tz_localize(None).normalize()
        series[c] = h
        a = t.history(period="5y", auto_adjust=True)["Close"].dropna()
        a.index = a.index.tz_localize(None).normalize()
        adj[c] = a
        dv = t.dividends
        print(f"[{c}] 야후 분배금 기록 {len(dv)}번, 최근 5년 합 {dv[dv.index.year >= 2021].sum():,.0f}원")
        try:
            j = requests.get(f"https://m.stock.naver.com/api/stock/{c}/integration", timeout=15, headers={"User-Agent": "Mozilla/5.0"}).json()
            print(f"[{c}] 네이버 지표: {_find(j, 'etfKeyIndicator')}")
        except Exception as e:
            print(f"[{c}] 네이버 지표 실패: {type(e).__name__}")
    print("\n".join(price_only(series) + price_only(adj, "분배금 재투자 기준")))
