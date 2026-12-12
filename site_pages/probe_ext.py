"""외부 의존 점검(12-12): 크롬을 뺀 ETF 자료 수집(get_etf_real_data)이 깃허브에서 실제로 채워지는지 본다.
upload.py probe-ext로 수동 실행. 출력은 [probe] 줄."""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def main():
    import etf_auto as ea
    macro = {"us_10y": "4.1%"}
    for t in ["069500.KS", "360750.KS", "458730.KS", "SPY", "SCHD", "JEPI"]:
        t0 = time.time()
        try:
            d = ea.get_etf_real_data(t, ea._create_chrome_driver(), macro) or {}
            h = d.get("top_holdings") or []
            top = ", ".join(f"{x['name']}({x['symbol']}) {x['weight']:.2f}%" for x in h[:3])
            print("[probe-hex]", f"{t}: 이름 {d.get('name')} · 보수 {d.get('expense_ratio')} · 보유 {len(h)}개 · {top} · 실적일 {d.get('earnings_info')} ({time.time()-t0:.1f}s)".encode().hex("."))
        except BaseException as e:
            print(f"[probe] {t}: 실패 {type(e).__name__} {str(e)[:150]}")


if __name__ == "__main__":
    main()
