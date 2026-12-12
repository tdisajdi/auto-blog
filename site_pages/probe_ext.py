"""12-12 외부 의존 점검(사용자 '불안정한 외부 기능 직접 만들 만한 것'): 셀레니움(크롬) 화면 긁기 vs 크롬 없이 받는 방법 비교.
실행: python site_pages/upload.py probe-ext  (깃허브 실행 - 작업 환경은 Yahoo·네이버가 막힘)"""
import os
import re
import sys
import time
from io import StringIO

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
US = ["SPY", "SCHD", "QQQ", "JEPI"]
KR = ["069500", "360750", "458730"]
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"}


def no_browser():
    import pandas as pd
    import requests
    import yfinance as yf
    for t in US:
        t0 = time.time()
        try:
            fd = yf.Ticker(t).funds_data
            ops = fd.fund_operations
            er = None
            if ops is not None and len(ops):
                row = [i for i in ops.index if "Expense" in str(i)]
                er = ops.loc[row[0]].iloc[0] if row else None
            th = fd.top_holdings
            print(f"[probe] 크롬없음 US {t}: 보수 {er} · 보유 {len(th) if th is not None else 0}개 {list(th.index[:3]) if th is not None and len(th) else ''} ({time.time()-t0:.1f}s)")
        except Exception as e:
            print(f"[probe] 크롬없음 US {t}: 실패 {type(e).__name__} {str(e)[:100]}")
    for c in KR:
        srcs = {
            "main": f"https://finance.naver.com/item/main.naver?code={c}",
            "integ": f"https://m.stock.naver.com/api/stock/{c}/integration",
            "etfana": f"https://m.stock.naver.com/api/stock/{c}/etfAnalysis",
            "etfbase": f"https://m.stock.naver.com/api/etf/{c}/basic",
            "wise": f"https://navercomp.wisereport.co.kr/v2/ETF/index.aspx?cmp_cd={c}",
        }
        for k, u in srcs.items():
            t0 = time.time()
            try:
                r = requests.get(u, headers=UA, timeout=15)
                if k in ("main",): r.encoding = "euc-kr"
                h = r.text
                i = max(h.find("구성종목"), h.find("구성자산"), h.find("CU"))
                ctx = re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", h[i:i+400])) if i >= 0 else ""
                keys = re.findall(r'"([a-zA-Z]{4,30})":\s*\[', h)[:12] if h.lstrip()[:1] in "{[" else []
                print(f"[probe] KR {c} {k}: HTTP {r.status_code} {len(h)}자 구성={i>=0} 배열키={keys} 앞뒤={ctx[:160]!r} ({time.time()-t0:.1f}s)")
            except Exception as e:
                print(f"[probe] KR {c} {k}: 실패 {type(e).__name__} {str(e)[:100]}")


def with_browser():
    t0 = time.time()
    try:
        from ondo.etf.data import _create_chrome_driver
        d = _create_chrome_driver()
    except Exception as e:
        print(f"[probe] 크롬 띄우기 실패 {type(e).__name__} {str(e)[:150]} ({time.time()-t0:.1f}s)")
        return
    print(f"[probe] 크롬 띄움 {time.time()-t0:.1f}s")
    import pandas as pd
    try:
        for t in US:
            t0 = time.time()
            try:
                d.get(f"https://finance.yahoo.com/quote/{t}")
                time.sleep(3)
                src = d.page_source
                m = re.search(r'Expense Ratio.{0,150}?(\d+\.?\d*)\s*%', src, re.I | re.S)
                d.get(f"https://finance.yahoo.com/quote/{t}/holdings")
                time.sleep(2)
                n = 0
                try:
                    n = sum(len(x) for x in pd.read_html(StringIO(d.page_source)) if "symbol" in x.to_string().lower())
                except Exception:
                    pass
                print(f"[probe] 크롬 US {t}: 보수 {m.group(1) if m else None} · 보유표 {n}줄 · 주소 {d.current_url[:60]} ({time.time()-t0:.1f}s)")
            except Exception as e:
                print(f"[probe] 크롬 US {t}: 실패 {type(e).__name__} {str(e)[:100]}")
        for c in KR:
            t0 = time.time()
            try:
                d.get(f"https://finance.naver.com/item/main.naver?code={c}")
                time.sleep(2)
                hold = [x for x in pd.read_html(StringIO(d.page_source)) if any("비중" in str(y) for y in x.columns)]
                print(f"[probe] 크롬 KR {c}: 보유표 {len(hold[0]) if hold else 0}줄 ({time.time()-t0:.1f}s)")
            except Exception as e:
                print(f"[probe] 크롬 KR {c}: 실패 {type(e).__name__} {str(e)[:100]}")
    finally:
        d.quit()


def main():
    no_browser()
    # with_browser()
    return 0


if __name__ == "__main__":
    sys.exit(main())
