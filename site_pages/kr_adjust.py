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


def hedge_table(hedged, usd, fx, plain=None):
    """환헤지 ETF(원화)·같은 자산의 미국 ETF(달러)·원/달러 → 같은 날짜로 맞춘 표와 요약 줄.
    한국 장은 미국보다 먼저 끝나므로 한국 날짜 d에는 미국의 d 앞 종가를 씀. 헤지 차이 = (1+환헤지)/(1+달러)-1."""
    import pandas as pd
    us = usd.dropna()
    us = us[~us.index.duplicated()]
    prev = pd.Series(us.values, index=us.index + pd.Timedelta(days=1))
    idx = hedged.dropna().index
    df = pd.DataFrame({"환헤지": hedged, "달러": prev.reindex(idx, method="ffill"), "환율": fx.dropna().reindex(idx, method="ffill")}).dropna()
    df["원화환산"] = df["달러"] * df["환율"]
    if plain is not None:
        df["환노출ETF"] = plain.reindex(df.index)
    return df


def hedge_lines(df, name):
    import pandas as pd
    cols = [c for c in ("달러", "원화환산", "환헤지", "환노출ETF", "환율") if c in df]
    pc = lambda a, b: (b / a - 1) * 100

    def line(tag, a, b):
        yrs = max((b.name - a.name).days / 365.25, 0.01)
        gap = ((1 + pc(a["환헤지"], b["환헤지"]) / 100) / (1 + pc(a["달러"], b["달러"]) / 100) - 1) * 100
        per = f" (연 {((1 + gap / 100) ** (1 / yrs) - 1) * 100:+.2f}%)" if yrs > 1.1 else ""
        return f"  {tag} {a.name.date()}~{b.name.date()}: " + ", ".join(f"{c} {pc(a[c], b[c]):+.1f}%" for c in cols if a[c] == a[c]) + f", 헤지 차이 {gap:+.2f}%{per}"
    out = [f"[hedge] {name}"]
    last = df.iloc[-1]
    for y in (10, 5, 3, 1):
        cut = df[df.index <= last.name - pd.DateOffset(years=y)]
        if len(cut):
            out.append(line(f"{y}년", cut.iloc[-1], last))
    out.append(line("전체", df.iloc[0], last))
    for y, g in df.groupby(df.index.year):
        before = df[df.index.year < y]
        if len(before):
            out.append(line(str(y), before.iloc[-1], g.iloc[-1]))
    for y in (1, 3, 5):      # 어느 날 샀든 y년 뒤 환헤지가 나았던 비율
        n = df[["환헤지", "원화환산"]]
        end = n.reindex(n.index + pd.DateOffset(years=y), method="ffill")
        ok = (n.index + pd.DateOffset(years=y)) <= last.name
        a, b = n[ok], end[ok]
        if len(a):
            w = (b["환헤지"].values / a["환헤지"].values) > (b["원화환산"].values / a["원화환산"].values)
            out.append(f"  {y}년 보유 {len(a):,}개 시작일 중 환헤지가 나은 비율 {w.mean() * 100:.1f}%")
    for c in cols:
        d = df[c].dropna()
        out.append(f"  최대 낙폭 전체 {c} {(d / d.cummax() - 1).min() * 100:.1f}%" + f" · 5년 {(lambda x: (x / x.cummax() - 1).min() * 100)(d[d.index > last.name - pd.DateOffset(years=5)]):.1f}%")
    return out


def hedge(pairs):
    """site_pages=kr-adjust:hedge,143850=SPY=360750,132030=GLD (환헤지=미국=환노출 국내)"""
    import yfinance as yf
    from ondo import kr_prices

    def us(t):
        c = yf.Ticker(t).history(period="max", auto_adjust=True)["Close"].dropna()
        c.index = c.index.tz_localize(None).normalize()
        return c
    fx = us("KRW=X")
    for p in pairs:
        h, u, *n = p.split("=")
        try:
            df = hedge_table(kr_prices.load(h, "2010-01-01")["Close"], us(u), fx, kr_prices.load(n[0], "2010-01-01")["Close"] if n else None)
            print("\n".join(hedge_lines(df, p)))
        except Exception as e:
            print(f"[hedge] {p} 확인 못 함: {type(e).__name__} {str(e)[:80]}")
    return 0


def won_lines(series, fx, years=10):
    """{이름: 분배금 재투자 달러 종가}, 원/달러 → 원화로 바꾼 해마다·최대 낙폭과, 첫 종목이 나머지보다 나았던 시작일 비율.
    회사 글 보강용(12-29 768): '그 주식을 직접 산 것과 그 주식이 든 ETF 중 어느 쪽이 나았나'."""
    import pandas as pd
    usd = pd.DataFrame(series).dropna()
    won = usd.mul(fx.dropna().reindex(usd.index, method="ffill"), axis=0).dropna()
    last = won.index[-1]
    out, first = [], list(won)[0]
    for tag, df in (("달러", usd), ("원화", won)):
        # 해마다는 전년도 마지막 거래일 대비라 시작 해의 앞 해 마지막 날을 넣는다
        d = df[df.index >= df[df.index <= last - pd.DateOffset(years=years)].index[-1]] if df.index[0] <= last - pd.DateOffset(years=years) else df
        out.append(f"{tag} 분배금 재투자 {d.index[0].date()}~{d.index[-1].date()}")
        for n in d:
            c, dd = d[n], d[n] / d[n].cummax() - 1
            low = dd.idxmin()
            top = c[:low].idxmax()
            back = c[low:][c[low:] >= c[top]]
            ys = {y: g.iloc[-1] / df[n][df.index.year < y].iloc[-1] * 100 - 100 for y, g in c.groupby(c.index.year) if (df.index.year < y).any() and y > c.index[0].year}
            out.append(f"  {n}: {c.iloc[-1] / c.iloc[0] * 100 - 100:+.1f}% (100만 원 → {c.iloc[-1] / c.iloc[0] * 100:,.0f}만 원), 최대 낙폭 {dd.min() * 100:.1f}% ({top.date()}→{low.date()}, 회복 {back.index[0].date() if len(back) else '아직'}), 해마다 "
                       + ", ".join(f"{y} {v:+.1f}%" for y, v in ys.items()))
    # 보유 기간별: 최근 years년 안에 산 모든 날 가운데 첫 종목이 더 나았던 비율
    w = won[won.index >= last - pd.DateOffset(years=years)]
    for y in (1, 3, 5):
        a = w[w.index <= last - pd.DateOffset(years=y)]
        b = w.reindex(a.index + pd.DateOffset(years=y), method="ffill")
        r = b.values / a.values
        k = list(w).index(first)
        out.append(f"  {y}년 보유 시작일 {len(a)}개: " + " · ".join(f"{first} > {n} {(r[:, k] > r[:, i]).mean() * 100:.1f}%" for i, n in enumerate(w) if i != k)
                   + " · 손실로 끝난 비율 " + " ".join(f"{n} {(r[:, i] < 1).mean() * 100:.1f}%" for i, n in enumerate(w)))
    return out


def won(tickers):
    """site_pages=kr-adjust:won,AAPL,SPY,QQQ,XLK"""
    import yfinance as yf

    def us(t):
        c = yf.Ticker(t).history(period="max", auto_adjust=True)["Close"].dropna()
        c.index = c.index.tz_localize(None).normalize()
        return c[~c.index.duplicated()]
    fx = us("KRW=X")
    print("\n".join(won_lines({t: us(t) for t in tickers}, fx)))
    return 0


def income_lines(price, divs, fx, years=10, won=1000):
    """{이름: 분할만 맞춘 달러 종가}, {이름: 주당 배당} → years년 전 마지막 거래일에 won만 원씩 샀을 때 해마다 받은 배당(세전, 배당은 다시 넣지 않음).
    배당 글 보강용(12-29 771): '배당률이 높은 쪽과 배당이 빨리 느는 쪽 중 실제로 더 받은 쪽은'. 다 찬 해만 '해마다'에, 올해는 따로."""
    import pandas as pd
    p = pd.DataFrame(price).dropna()
    fx = fx.dropna()
    last = p.index[-1]
    out = []
    for y0 in (years, 5):
        buy = p[p.index.year < last.year - y0].index
        if not len(buy):
            out.append(f"[배당 {y0}년] 자료 짧음(첫날 {p.index[0].date()})")
            continue
        buy = buy[-1]
        f0 = fx.asof(buy)
        out.append(f"[배당 {y0}년] {buy.date()} 종가에 {won:,}만 원씩(원/달러 {f0:,.1f}), {last.date()}까지, 세전·배당은 다시 넣지 않음")
        for n in p:
            d = divs[n][(divs[n].index > buy) & (divs[n].index <= last)]
            sh = won / (p[n][buy] * f0)                      # 만 원 단위
            w = d * [fx.asof(x) for x in d.index] * sh
            yw, yd = w.groupby(w.index.year).sum(), d.groupby(d.index.year).sum()
            prev = divs[n][divs[n].index.year == buy.year].sum()
            full = [y for y in yd.index if y < last.year]
            out.append(f"  {n}: 산 값 ${p[n][buy]:.2f}, 산 해 배당률 {prev / p[n][buy] * 100:.2f}%, 받은 배당 합계 {w.sum():,.1f}만 원, 평가액 {sh * p[n].iloc[-1] * fx.asof(last):,.0f}만 원"
                       + f", 주당 배당 {buy.year}→{full[-1]} 연평균 {((yd[full[-1]] / prev) ** (1 / (full[-1] - buy.year)) - 1) * 100:+.1f}%" if prev and full else f"  {n}: 산 해 배당 기록 없음")
            out.append(f"    해마다 만 원: " + ", ".join(f"{y} {v:.1f}" for y, v in yw.items()))
            cnt = divs[n].groupby(divs[n].index.year).size()      # 12-29: 야후에 지급 한 번이 빠지면 그 해 배당·증가율이 틀림
            odd = [y for y in cnt.index if buy.year <= y <= last.year and cnt[y] != cnt.mode().max()]
            for y in odd:
                out.append(f"    ⚠️ {y} 지급 {cnt[y]}번(보통 {cnt.mode().max()}번): " + ", ".join(f"{i.date()} ${v:.4f}" for i, v in divs[n][divs[n].index.year == y].items()))
            out.append(f"    산 값 대비(달러) %: " + ", ".join(f"{y} {v / p[n][buy] * 100:.2f}" for y, v in yd.items()))
    return out


def income(tickers):
    """site_pages=kr-adjust:div,SCHD,VYM,DGRO,VIG (맨 앞에 9 같은 숫자를 넣으면 9년 전부터)"""
    years = int(tickers.pop(0)) if tickers[0].isdigit() else 10
    import yfinance as yf

    def day(c):
        c = c.dropna()
        c.index = c.index.tz_localize(None).normalize()
        return c[~c.index.duplicated()]
    fx = day(yf.Ticker("KRW=X").history(period="max")["Close"])
    h = {t: yf.Ticker(t).history(period="max", auto_adjust=False) for t in tickers}
    print("\n".join(income_lines({t: day(h[t]["Close"]) for t in tickers}, {t: day(h[t]["Dividends"][h[t]["Dividends"] > 0]) for t in tickers}, fx, years)))
    return 0


def implied_dists(adj, raw, tol=0.002):
    """수정주가(adj)/원주가(raw) 비율이 뛴 날 = 분배락일. → [(날짜, 추정 분배금)]. 야후 기록과 따로 구해 서로 대조한다."""
    import pandas as pd
    df = pd.DataFrame({"a": adj, "r": raw}).dropna()
    q = df["a"] / df["r"]
    # 하루 반올림 흔들림을 빼려고 앞뒤 3일 가운데값끼리 견준다
    out = []
    # 끝의 며칠도 본다(12-30: 12-29 분배락을 놓쳐 069500 2026년이 +36.0% 대신 +34.4%로 나옴 - 야후는 며칠 늦게 적는다)
    for i in range(3, len(q)):
        a, b = q.iloc[i - 3:i].median(), q.iloc[i:i + 3].median()
        step = q.iloc[i] / q.iloc[i - 1] - 1
        if step > tol and b / a - 1 > tol:
            out.append((q.index[i], (1 - a / b) * df["r"].iloc[i - 1]))
    return out


def close_gaps(adj, raw, tol=0.003):
    """수정주가와 원주가의 하루 변동률이 크게 다른 날(분배락 말고 종가 자체가 다름). 12-30 1834: 두 자료의 069500 2026년이 +36.0%와 +34.4%."""
    import pandas as pd
    df = pd.DataFrame({"a": adj, "r": raw}).dropna()
    r = (df["a"].pct_change() - df["r"].pct_change())
    return [(d, df["a"][d], df["r"][d], v * 100) for d, v in r.items() if abs(v) > tol and d.year == df.index[-1].year]


def total_return(adj, raw, divs):
    """두 자료의 분배금을 합쳐 재투자 기준 시리즈를 만든다 → (원주가, 재투자, 분배금, 야후에 없던 것, 수정주가에 없던 것)."""
    import pandas as pd
    raw = raw.dropna()
    own = implied_dists(adj, raw)
    near = lambda d, xs: any(abs((d - x).days) <= 5 for x in xs)
    miss = [(d, v) for d, v in own if not near(d, divs.index)]
    only = [d for d in divs.index if raw.index[0] < d and not near(d, [x for x, _ in own])]
    allv = pd.concat([divs, pd.Series({d: v for d, v in miss}, dtype=float)]).sort_index()
    allv = allv[(allv.index > raw.index[0]) & (allv.index <= raw.index[-1])]
    tr = raw.copy().astype(float)
    for d, v in allv.items():
        p = raw[raw.index < d].iloc[-1]
        tr[tr.index < d] *= 1 - v / p
    return raw, tr, allv, miss, only


def rotate_lines(series, bench, names, start):
    """해마다 전년도 1등(꼴찌)을 다음 해 1년 드는 것과 기준 ETF 견주기. series: {코드: 재투자 시리즈}, start: 첫 순위를 매기는 해.
    12-30 회의(IDEAS 28). 마지막 해가 안 끝났으면 그 날까지."""
    yr = {}
    for c, x in series.items():
        ends = x.groupby(x.index.year).last()
        yr[c] = (ends / ends.shift(1) - 1).dropna()
    pick = [c for c in series if c != bench]
    short = [c for c in pick if start not in yr[c].index]
    pick = [c for c in pick if c not in short]
    last = max(yr[bench].index)
    nm = lambda c: f"{names.get(c, c)}({c})"
    cum, win, out = {"1등": 1.0, "꼴찌": 1.0, "평균": 1.0, "기준": 1.0}, [0, 0], []
    out.append(f"[1등 갈아타기] 업종 ETF {len(pick)}개: " + ", ".join(nm(c) for c in pick) + f" / 기준 {nm(bench)} / 분배금 재투자·세전·매매 비용 뺌"
               + (f" / 자료 짧아 뺀 것 {short}" if short else ""))
    for y in range(start, last):
        o = sorted(pick, key=lambda c: -yr[c][y])
        n = {c: yr[c][y + 1] for c in pick}
        rank = sorted(pick, key=lambda c: -n[c]).index(o[0]) + 1
        got = {"1등": n[o[0]], "꼴찌": n[o[-1]], "평균": sum(n.values()) / len(n), "기준": yr[bench][y + 1]}
        for k, v in got.items():
            cum[k] *= 1 + v
        win[0] += got["1등"] > got["기준"]
        win[1] += got["꼴찌"] > got["기준"]
        out.append(f"  {y}년 1등 {nm(o[0])} {yr[o[0]][y] * 100:+.1f}% → {y + 1}년 {got['1등'] * 100:+.1f}%({len(pick)}개 중 {rank}등) | "
                   f"{y}년 꼴찌 {nm(o[-1])} {yr[o[-1]][y] * 100:+.1f}% → {y + 1}년 {got['꼴찌'] * 100:+.1f}% | 기준 {y + 1}년 {got['기준'] * 100:+.1f}% | {len(pick)}개 평균 {got['평균'] * 100:+.1f}%")
        if y + 1 >= last - 1:
            out.append(f"  누적 {start + 1}~{y + 1}년: " + " · ".join(f"{k} {v * 100 - 100:+.1f}%" for k, v in cum.items())
                       + f" (기준을 이긴 해: 1등 {win[0]}번, 꼴찌 {win[1]}번 / {y + 1 - start}번)")
    return out


def rotate(args):
    """site_pages=kr-adjust:rotate,2015,069500,091160,... (첫 순위 해, 기준, 업종들)"""
    import FinanceDataReader as fdr
    import yfinance as yf
    from ondo.kr_prices import closed_only
    start, bench, codes = int(args[0]), args[1], args[1:]
    ser, end = {}, set()
    for c in codes:
        h = yf.Ticker(f"{c}.KS").history(start="2014-06-01", auto_adjust=False)
        h.index = h.index.tz_localize(None).normalize()
        a = closed_only(fdr.DataReader(c, "2014-06-01"))["Close"]
        ser[c] = total_return(a, closed_only(h)["Close"], h["Dividends"][h["Dividends"] > 0])[1]
        end.add(str(ser[c].index[-1].date()))
    try:
        lst = fdr.StockListing("ETF/KR")
        names = dict(zip(lst["Symbol"].astype(str), lst["Name"]))
    except Exception:
        names = {}
    print("\n".join(rotate_lines(ser, bench, names, start)))
    print(f"  끝 날짜: {sorted(end)}")
    return 0


def dist_lines(name, adj, raw, divs):
    """두 자료의 분배금을 합쳐(한쪽에만 있으면 표시) 해마다 가격만·분배금 재투자 수익률. 12-30: 야후에 KODEX 은행 2022년 분배금이 통째로 없었음."""
    import pandas as pd
    raw, tr, allv, miss, only = total_return(adj, raw, divs)
    out = [f"[분배금 대조] {name} {raw.index[0].date()}~{raw.index[-1].date()}",
           "  야후에 없음: " + (", ".join(f"{d.date()} 약 {v:,.0f}원({v / raw[raw.index < d].iloc[-1] * 100:.1f}%)" for d, v in miss) or "없음"),
           "  수정주가에 없음: " + (", ".join(f"{d.date()} {divs[d]:,.0f}원" for d in only) or "없음"),
           "  해마다 분배금(원): " + ", ".join(f"{y} {v:,.0f}" for y, v in allv.groupby(allv.index.year).sum().items())]
    for tag, c in (("가격만", raw), ("분배금 재투자", tr)):
        ys = [(y, g.iloc[-1], c[c.index.year < y]) for y, g in c.groupby(c.index.year)]
        out.append(f"  {tag}: " + ", ".join(f"{y} {e / b.iloc[-1] * 100 - 100:+.1f}%" for y, e, b in ys if len(b)))
        for y0 in sorted({raw.index[-1].year - 11, raw.index[-1].year - 10}):
            w = c[c.index.year <= y0]
            if len(w):
                full, x = c[c.index.year < raw.index[-1].year].iloc[-1], c[c.index >= w.index[-1]]
                dd = x / x.cummax() - 1
                out.append(f"    {w.index[-1].date()} → 지난해 말 {full / w.iloc[-1] * 100 - 100:+.1f}% · 마지막 날 {c.iloc[-1] / w.iloc[-1] * 100 - 100:+.1f}% · 최대 낙폭 {dd.min() * 100:.1f}% ({x[:dd.idxmin()].idxmax().date()}→{dd.idxmin().date()})")
    return out


def dist(codes):
    """site_pages=kr-adjust:dist,091170,069500"""
    import FinanceDataReader as fdr
    import yfinance as yf
    from ondo.kr_prices import closed_only
    for c in codes:
        h = yf.Ticker(f"{c}.KS").history(start="2014-06-01", auto_adjust=False)
        h.index = h.index.tz_localize(None).normalize()
        a = closed_only(fdr.DataReader(c, "2014-06-01"))["Close"]
        r = closed_only(h)["Close"]
        print("\n".join(dist_lines(c, a, r, h["Dividends"][h["Dividends"] > 0])))
        print("  종가가 다른 날(수정주가·원주가·하루 변동 차이%p): " + (", ".join(f"{d.date()} {x:,.0f}/{y:,.0f} {v:+.2f}" for d, x, y, v in close_gaps(a, r)) or "없음"))
        print("  마지막 5일: " + ", ".join(f"{d.date()} {a.get(d, float('nan')):,.0f}/{v:,.0f}" for d, v in r.tail(5).items()))
    return 0


def fees(codes):
    """site_pages=kr-adjust:fee,277630,...  네이버 모바일의 두 보수 값(펀드보수·totalFee) 대조. 12-29 1801: 0.12%와 0.15%로 다름."""
    from ondo.etf import universe as u
    import requests
    for c in codes:
        try:
            j = requests.get(u.NAVER_KR_INFO_URL.format(code=c), timeout=15, headers={"User-Agent": "Mozilla/5.0"}).json()
            a, b = u._naver_kr_pairs(j).get("펀드보수"), (u._find_key(j, "etfKeyIndicator") or {}).get("totalFee")
            same = a and b is not None and abs(float(str(a).strip("%")) - float(b)) < 1e-6
            print(f"[보수] {c} 펀드보수 {a} · 총보수 {b} {'같음' if same else '다름'}")
        except Exception as e:
            print(f"[보수] {c} 확인 못 함: {type(e).__name__}")
    return 0


def main(codes):
    import FinanceDataReader as fdr
    import yfinance as yf
    if codes and codes[0] == "hedge":
        return hedge(codes[1:])
    if codes and codes[0] == "fee":
        return fees(codes[1:])
    if codes and codes[0] == "dist":
        return dist(codes[1:])
    if codes and codes[0] == "rotate":
        return rotate(codes[1:])
    if codes and codes[0] == "div":
        return income(codes[1:])
    if codes and codes[0] == "won":
        return won(codes[1:])
    if codes and codes[0] == "long":         # kr-adjust:long,277630,069500 - 가장 늦게 상장한 날부터 전부
        compare(codes[1:], "max")
        return 0
    if codes and codes[0] == "audit":
        return audit(codes[1:])
    if codes and codes[0] == "returns":      # kr-adjust:returns,395160=2026-12-01,...
        from ondo import kr_prices
        for x in codes[1:]:
            c, day = x.split("=")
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


def compare(codes, period="5y"):
    import requests
    import yfinance as yf
    series, adj = {}, {}
    for c in codes:
        t = yf.Ticker(f"{c}.KS")
        h = t.history(period=period, auto_adjust=False)["Close"].dropna()
        h.index = h.index.tz_localize(None).normalize()
        series[c] = h
        a = t.history(period=period, auto_adjust=True)["Close"].dropna()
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
