"""12-08 국내 ETF 가격 기준 확인: 우리 자료(fdr)의 종가가 분배금 반영(수정)인지 원주가인지
야후 원주가(auto_adjust=False)·배당 반영(auto_adjust=True)과 같은 날끼리 비교. site_pages=kr-adjust:498400,069500"""


def main(codes):
    import FinanceDataReader as fdr
    import yfinance as yf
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
