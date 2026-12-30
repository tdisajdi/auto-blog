"""글 속 주가 숫자를 원자료로 다시 확인(12-01): 10년 최고 종가·날짜, 마지막 종가, 최고가 대비, 시가총액.
이 작업 환경은 Yahoo가 막혀 있어 깃허브 실행(site_pages=price-check:GOOGL,TSLA)으로 돌린다."""
import sys

import yfinance as yf


def main(tickers):
    for t in tickers:
        try:
            h = yf.Ticker(t).history(period="10y", auto_adjust=True)["Close"].dropna()
            hi_d = h.idxmax()
            try:
                cap = yf.Ticker(t).fast_info["marketCap"]
            except Exception:
                cap = None
            capt = f", 시가총액 {cap / 1e12:,.2f}조" if cap else ", 시가총액 못 받음"
            print(f"[price-check] {t}: 10년 최고 종가 {h.max():,.2f} ({hi_d:%Y-%m-%d}), 마지막 종가 {h.iloc[-1]:,.2f} "
                  f"({h.index[-1]:%Y-%m-%d}), 최고가 대비 {(h.iloc[-1] / h.max() - 1) * 100:+.1f}%{capt}")
            yrs = h.groupby(h.index.year).size()      # 12-02 자료 빈 구간 확인(CSI300 현지 블록 빠짐)
            print(f"[price-check] {t}: 행 {len(h):,}개, 첫 날 {h.index[0]:%Y-%m-%d}, 해마다 행 수 " + ", ".join(f"{y}:{n}" for y, n in yrs.items()))
            last = h.groupby(h.index.year).last()      # 12-30 776: 해마다 금리(^TNX)가 얼마나 움직였나
            print(f"[price-check] {t}: 해마다 마지막 종가 " + ", ".join(f"{y} {v:,.3f}" for y, v in last.items()))
        except Exception as e:
            print(f"[price-check] {t}: 실패 {type(e).__name__}: {e}")


if __name__ == "__main__":
    main([x for x in (sys.argv[1] if len(sys.argv) > 1 else "").split(",") if x])
