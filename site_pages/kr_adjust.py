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
    return 0
