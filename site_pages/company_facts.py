"""기업 글 자료만 뽑아 보기(12-02 T15): Gemini 없이 Yahoo 자료로 작가가 받을 사실 자료와 표를 출력.
이 작업 환경은 Yahoo가 막혀 있어 깃허브 실행(site_pages=company-facts:NVDA,005930)으로 돌린다. 한국 ETF 비중(크롬)은 건너뜀."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ondo import company as co


def main(tickers):
    for raw in tickers:
        t = co.norm(raw)
        print(f"===== {t} =====")
        try:
            profile, fin, dd, div, weights, extra = co._collect(t, None, {})
            facts, html = co.build(t, profile=profile, fin=fin, dd=dd, div=div, weights=weights, usd_krw=1400, **extra)
            print(facts)
            print(f"[자료 글자 수] {len(facts):,} / 표 {html.count('<table')}개")
        except Exception as e:
            print(f"❌ {t}: {type(e).__name__}: {e}")


if __name__ == "__main__":
    main([x for x in (sys.argv[1] if len(sys.argv) > 1 else "").split(",") if x])
