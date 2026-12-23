"""국내 ETF 종가(분배금 재투자 기준) 한 곳에서 받기.
12-23 466930: FDR 수정주가에 2026-04-29 분배금 392원이 빠져 3년 수익률이 +133.3%(야후 +136.9%) → 분배락일 앞뒤 비율로 빠진 분배금을 찾아 채운다.
야후를 못 받거나 분배금 기록이 없으면 FDR 값 그대로."""


def missing_dividends(f, raw, divs, tol=0.002):
    """우리 종가(f)와 원주가(raw)의 비율이 분배락일 앞뒤로 안 바뀌면 그 분배금이 우리 자료에 빠진 것 → [(날짜, 금액, 직전 종가 대비 %)]."""
    import pandas as pd
    df = pd.DataFrame({"f": f, "r": raw}).dropna()
    q, out = df["f"] / df["r"], []
    for d, v in divs.items():
        a, b = q[q.index < d], q[q.index >= d]
        if v <= 0 or a.empty or b.empty:
            continue
        w = v / df["r"][q.index < d].iloc[-1]
        if w > tol and b.iloc[0] / a.iloc[-1] - 1 < w / 2:
            out.append((d.date(), v, w * 100))
    return out


def fill_dividends(close, raw, divs):
    """빠진 분배금만큼 분배락일 전 종가를 낮춘 새 시리즈(원래 것은 그대로)."""
    import pandas as pd
    out = close.astype(float).copy()
    for d, _, w in missing_dividends(close, raw, divs):
        out[out.index < pd.Timestamp(d)] *= 1 - w / 100
    return out


def closed_only(df, now=None):
    """장이 안 끝난 오늘 줄은 뺀다(한국 15:40 전). 12-23 1247: 장중 가격이 '그날 기준'으로 적혀 1개월이 -2.02%(종가 +4.21%)로 나감."""
    import pandas as pd
    now = now or pd.Timestamp.now(tz="Asia/Seoul").tz_localize(None)
    if df is None or df.empty or (now.hour, now.minute) >= (15, 40):
        return df
    return df[df.index < now.normalize()]


def load(code, start=None):
    """FDR 일별 가격표에서 Close만 빠진 분배금을 채워 돌려준다(끝난 날 종가까지만)."""
    import FinanceDataReader as fdr
    df = closed_only(fdr.DataReader(code, start) if start else fdr.DataReader(code))
    if df is None or df.empty:
        return df
    try:
        import yfinance as yf
        t = yf.Ticker(f"{code}.KS")
        h = t.history(period="6y", auto_adjust=False)
        raw, dv = h["Close"].dropna(), h["Dividends"]
        raw.index, dv.index = raw.index.tz_localize(None).normalize(), dv.index.tz_localize(None).normalize()
        new = fill_dividends(df["Close"], raw, dv[dv > 0])
        if not new.equals(df["Close"].astype(float)):
            print(f"   ℹ️ {code}: 가격 자료에 빠진 분배금을 채움 " + ", ".join(f"{d} {v:,.0f}원" for d, v, _ in missing_dividends(df["Close"], raw, dv[dv > 0])))
        df = df.copy()
        df["Close"] = new
    except Exception as e:
        print(f"   ℹ️ {code}: 분배금 대조 못 함({type(e).__name__}) - 원래 값 그대로")
    return df


def change(close, months):
    """달력 기준 months달 전 종가 대비 %(그날이 휴장이면 직전 거래일). 상장이 더 짧으면 None.
    12-23: 거래일 수(1년=250일)로 재면 국내는 1년이 일주일 넘게 길어져 네이버 숫자와 어긋났음(466930 1년)."""
    import pandas as pd
    c = close.dropna()
    if c.empty:
        return None
    before = c[c.index <= c.index[-1] - pd.DateOffset(months=months)]
    return None if before.empty else float((c.iloc[-1] / before.iloc[-1] - 1) * 100)


def last_years(df, years=5):
    """마지막 날부터 달력 years년 안의 줄."""
    import pandas as pd
    return df[df.index > df.index[-1] - pd.DateOffset(years=years)]
