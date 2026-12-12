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
