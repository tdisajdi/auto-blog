"""12-12 '기준을 합친 ondo 볼린저' 실제 확인: 여러 조건을 겹치면 앞으로 20·60거래일 수익이 더 잘 맞나?
S&P 500·코스피 일봉 전체. 신호 다음 날부터 잰 수익(같은 날 종가로 사는 것 아님은 무시할 만큼 작음).
겹치는 신호는 20거래일 안 것을 하나로 묶어 '독립 사건 수'도 같이 센다. 앞(~2007)·뒤(2008~) 나눠 안정성 확인.
실행: python site_pages/upload.py boll-test"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def series(closes):
    n = len(closes)
    pb, rs, ma200, ma50 = [None] * n, [None] * n, [None] * n, [None] * n
    for i in range(19, n):
        w = closes[i - 19:i + 1]
        m = sum(w) / 20
        sd = (sum((v - m) ** 2 for v in w) / 20) ** 0.5
        pb[i] = (closes[i] - (m - 2 * sd)) / (4 * sd) if sd else None
    for i in range(199, n):
        ma200[i] = sum(closes[i - 199:i + 1]) / 200
    for i in range(49, n):
        ma50[i] = sum(closes[i - 49:i + 1]) / 50
    up = dn = 0.0
    for i in range(1, n):
        c = closes[i] - closes[i - 1]
        if i <= 14:
            up += max(c, 0) / 14
            dn += max(-c, 0) / 14
        else:
            up = (up * 13 + max(c, 0)) / 14
            dn = (dn * 13 + max(-c, 0)) / 14
        if i >= 14:
            rs[i] = 100.0 if dn == 0 else 100 - 100 / (1 + up / dn)
    return pb, rs, ma200, ma50


def report(name, dates, closes):
    pb, rs, ma200, ma50 = series(closes)
    n = len(closes)
    rules = {
        "모든 날(기준)": lambda i: True,
        "A 하단 밑(%B<0)": lambda i: pb[i] < 0,
        "B A+RSI<30": lambda i: pb[i] < 0 and rs[i] < 30,
        "C B+200일선 위": lambda i: pb[i] < 0 and rs[i] < 30 and closes[i] > ma200[i],
        "D B+200일선 아래": lambda i: pb[i] < 0 and rs[i] < 30 and closes[i] < ma200[i],
        "E 상단 위(%B>1)": lambda i: pb[i] > 1,
        "F E+RSI>70": lambda i: pb[i] > 1 and rs[i] > 70,
    }
    print(f"\n=== {name} {dates[0]}~{dates[-1]} 일봉 {n}개 ===")
    for H in (20, 60):
        print(f"-- 앞으로 {H}거래일 --")
        for lab, f in rules.items():
            for part, lo, hi in (("전체", "0000", "9999"), ("~2007", "0000", "2008"), ("2008~", "2008", "9999")):
                idx = [i for i in range(200, n - H) if lo <= dates[i] < hi and f(i)]
                if not idx:
                    print(f"{lab:16} {part:6} 신호 0")
                    continue
                r = [closes[i + H] / closes[i] - 1 for i in idx]
                ev, last = 0, -999
                for i in idx:
                    if i - last > 20:
                        ev += 1
                    last = i
                print(f"{lab:16} {part:6} 날 {len(idx):5} 사건 {ev:4}  평균 {sum(r)/len(r)*100:6.2f}%  오른 비율 {sum(x > 0 for x in r)/len(r)*100:5.1f}%  최악 {min(r)*100:6.1f}%")


def main():
    import yfinance as yf
    for t, name in (("^GSPC", "S&P 500"), ("^KS11", "코스피")):
        h = yf.Ticker(t).history(period="max")
        h = h[h["Close"].notna()]
        h = h[h.index >= "1985-01-01"]
        report(name, [f"{i:%Y-%m-%d}" for i in h.index], [float(v) for v in h["Close"]])
    return 0


if __name__ == "__main__":
    sys.exit(main())


def fan(name, dates, closes, H=60, step=5):
    """12-12 '온도 깔때기' 확인: 오늘 밴드 폭(변동성)과 비슷했던 과거 날들의 H일 뒤 수익 분포로 앞쪽 범위(10~90%)를 그리면
    실제 결과가 그 안에 몇 % 들어가나(그 날 이전 자료만 씀 = 미래 엿보기 없음). 80%에 가까우면 '정직한 범위'."""
    n = len(closes)
    bw = [None] * n
    for i in range(19, n):
        w = closes[i - 19:i + 1]
        m = sum(w) / 20
        bw[i] = 4 * (sum((v - m) ** 2 for v in w) / 20) ** 0.5 / m
    fwd = [closes[i + H] / closes[i] - 1 if i + H < n else None for i in range(n)]
    res = {"같은 폭": [0, 0, []], "폭 무시": [0, 0, []]}
    for i in range(2520 + 19, n - H, step):
        past = [j for j in range(19, i - H)]
        bws = sorted(bw[j] for j in past)
        q = [bws[int(len(bws) * k / 5)] for k in range(1, 5)]
        band = lambda v: sum(v > x for x in q)
        for lab, sel in (("같은 폭", [j for j in past if band(bw[j]) == band(bw[i])]), ("폭 무시", past)):
            r = sorted(fwd[j] for j in sel)
            lo, hi = r[int(len(r) * 0.1)], r[int(len(r) * 0.9)]
            res[lab][0] += 1
            res[lab][1] += lo <= fwd[i] <= hi
            res[lab][2].append(hi - lo)
    print(f"\n=== 깔때기 {name} {H}일, 10~90% 범위(목표 80%) ===")
    for lab, (t, ok, w) in res.items():
        print(f"{lab}: 실제가 범위 안 {ok/t*100:.1f}% ({t}번) · 범위 폭 평균 {sum(w)/len(w)*100:.1f}%p · 좁을 때 {min(w)*100:.1f} 넓을 때 {max(w)*100:.1f}")


def main_fan():
    import yfinance as yf
    for t, name in (("^GSPC", "S&P 500"), ("^KS11", "코스피")):
        h = yf.Ticker(t).history(period="max")
        h = h[h["Close"].notna()]
        h = h[h.index >= "1985-01-01"]
        fan(name, [f"{i:%Y-%m-%d}" for i in h.index], [float(v) for v in h["Close"]])
    return 0


def fan_data(dates, closes, H=60):
    """시안용 자료: 오늘 깔때기(5일 간격 10·25·50·75·90%) + 60일 전 깔때기(유령) + 날마다 '60일 전 깔때기 안이었나'(성적표)."""
    n = len(closes)
    bw = [None] * n
    for i in range(19, n):
        w = closes[i - 19:i + 1]
        m = sum(w) / 20
        bw[i] = 4 * (sum((v - m) ** 2 for v in w) / 20) ** 0.5 / m

    def funnel(i):                       # i날 기준, i날 이전에 결과가 다 나온 날만 사용
        past = range(19, i - H)
        bws = sorted(bw[j] for j in past)
        q = [bws[int(len(bws) * k / 5)] for k in range(1, 5)]
        band = lambda v: sum(v > x for x in q)
        sel = [j for j in past if band(bw[j]) == band(bw[i])]
        out = []
        for h in range(5, H + 1, 5):
            r = sorted(closes[j + h] / closes[j] - 1 for j in sel)
            out.append([h] + [round(closes[i] * (1 + r[int(len(r) * p)]), 2) for p in (.1, .25, .5, .75, .9)])
        return out, band(bw[i]), len(sel)
    now, quint, cnt = funnel(n - 1)
    ghost, _, _ = funnel(n - 1 - H)
    score, hit_all, tot_all = [], 0, 0
    for i in range(2520 + 19 + H, n, 1 if n - 1 - 260 < 0 else 1):
        if i < n - 260 and (i % 5):
            continue
        f, _, _ = funnel(i - H)
        lo, hi = f[-1][1], f[-1][5]
        ok = lo <= closes[i] <= hi
        if i >= n - 260:
            score.append([dates[i], int(ok)])
        else:
            hit_all += ok
            tot_all += 1
    return {"date": dates[-1], "close": closes[-1], "quint": quint, "cnt": cnt, "now": now, "ghost": ghost,
            "ghost_from": dates[n - 1 - H], "score": score, "hit_old": [hit_all, tot_all],
            "closes": [[d, round(c, 2)] for d, c in zip(dates[-126:], closes[-126:])]}


def main_fandata():
    import json
    import yfinance as yf
    out = {}
    for t, key in (("^GSPC", "spx"), ("^KS11", "kospi")):
        h = yf.Ticker(t).history(period="max")
        h = h[h["Close"].notna()]
        h = h[h.index >= "1985-01-01"]
        out[key] = fan_data([f"{i:%Y-%m-%d}" for i in h.index], [float(v) for v in h["Close"]])
    print("FANJSON:" + json.dumps(out, ensure_ascii=False, separators=(",", ":")))
    return 0


WORLD = [("^GSPC", "S&P 500", "US"), ("^IXIC", "나스닥", "US"), ("^KS11", "코스피", "KR"), ("^KQ11", "코스닥", "KR"),
         ("^N225", "닛케이 225", "JP"), ("^TWII", "대만 가권", "TW"), ("^HSI", "항셍", "HK"), ("000001.SS", "상하이 종합", "CN"),
         ("^BSESN", "센섹스", "IN"), ("^GDAXI", "DAX", "DE"), ("^FTSE", "FTSE 100", "UK"), ("^FCHI", "CAC 40", "FR"),
         ("^STOXX50E", "유로스톡스 50", "EU"), ("^AXJO", "ASX 200", "AU"), ("^GSPTSE", "TSX", "CA"), ("^BVSP", "보베스파", "BR")]


def main_heat():
    """체온 확인 + 시안 자료. 출력: 표(확인용) + HEATB64:base64(JSON) (깃허브가 { }를 가려서)."""
    import base64
    import json
    import numpy as np
    import yfinance as yf
    from ondo.heat import PARTS, temps
    out = {"world": [], "detail": {}}
    for t, name, cc in WORLD:
        try:
            h = yf.Ticker(t).history(period="max")
            h = h[h["Close"].notna()]
            h = h[h.index >= "1985-01-01"]
            if len(h) < 1500:
                print(name, "자료 부족")
                continue
        except Exception as e:
            print(name, "못 받음", type(e).__name__)
            continue
        dates = [f"{i:%Y-%m-%d}" for i in h.index]
        c = [float(v) for v in h["Close"]]
        tt, pct = temps(c)
        last = len(c) - 1
        prev5 = tt[last - 5] if last >= 5 else np.nan
        out["world"].append({"t": t, "name": name, "cc": cc, "date": dates[-1], "close": round(c[-1], 2),
                             "temp": round(float(tt[last]), 1), "d5": round(float(tt[last] - prev5), 1),
                             "chg20": round((c[-1] / c[-21] - 1) * 100, 1),
                             "parts": {k: round(float(pct[k][last]), 0) for k, _, _ in PARTS}})
        print(f"{name:10} {dates[-1]} 체온 {tt[last]:5.1f}° (5일 전 {prev5:5.1f}) " + " ".join(f"{k}{pct[k][last]:.0f}" for k, _, _ in PARTS))
        if t not in ("^GSPC", "^KS11"):
            continue
        ok = ~np.isnan(tt)
        print(f"\n=== {name} 체온 확인 ({dates[0]}~) ===")
        for d in ("2000-03-24", "2002-10-09", "2007-10-09", "2008-11-20", "2011-09-22", "2018-01-26", "2020-02-19", "2020-03-23",
                  "2021-12-31", "2022-10-12", "2024-07-16", "2025-04-08"):
            i = next((k for k, x in enumerate(dates) if x >= d), None)
            if i is not None and ok[i]:
                print(f"  {dates[i]} {tt[i]:5.1f}°")
        for H in (20, 60, 250):
            print(f" -- 앞으로 {H}거래일, 체온 구간별 --")
            for lo in range(0, 100, 20):
                for part, a, b in (("전체", "0", "9"), ("~2007", "0", "2008"), ("2008~", "2008", "9")):
                    idx = [i for i in range(len(c) - H) if ok[i] and lo <= tt[i] < lo + 20 and a <= dates[i] < b]
                    if len(idx) < 20:
                        print(f"  {lo:2}~{lo + 20:3}° {part:6} 날 {len(idx)}")
                        continue
                    r = np.array([c[i + H] / c[i] - 1 for i in idx])
                    print(f"  {lo:2}~{lo + 20:3}° {part:6} 날 {len(idx):5} 평균 {r.mean() * 100:6.2f}% 오른 비율 {(r > 0).mean() * 100:5.1f}% 최악 {r.min() * 100:6.1f}% 최고 {r.max() * 100:6.1f}%")
        months = {}
        for i in np.where(ok)[0]:
            months.setdefault(dates[i][:7], []).append(float(tt[i]))     # 줄무늬는 그 달 평균(월말 하루는 들쭉날쭉)
        out["detail"][t] = {"months": [(m, round(sum(v) / len(v), 1)) for m, v in months.items()],
                            "days": [[dates[i], round(float(tt[i]), 1), round(c[i], 2)] for i in range(len(c) - 1300, len(c))],
                            "parts_days": {k: [round(float(x), 0) for x in pct[k][-260:]] for k, _, _ in PARTS}}
    print("HEATB64:" + base64.b64encode(json.dumps(out, ensure_ascii=False).encode()).decode())
    return 0
