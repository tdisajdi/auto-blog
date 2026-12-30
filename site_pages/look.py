"""자료 보기 도구 묶음(12-02): 깃허브 수동 실행 스크립트가 21,000자 제한에 가까워(백로그 107) 분기를 파이썬으로 옮김.
site_pages=price-check:GOOGL,TSLA | company-facts:NVDA,005930 | div-dates:005930.KS"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

TOOLS = {"price-check": "price_check", "company-facts": "company_facts", "div-dates": "div_dates", "kr-adjust": "kr_adjust"}


def main(spec):
    name, _, arg = (spec or "").partition(":")
    if name == "suggest":     # 12-16 주간 회의: 구글·네이버 자동완성(검색 수요 확인) - suggest:커버드콜 ETF,코스닥150 ETF
        import topic_engine as te
        for q in [x.strip() for x in re.sub(r"[^0-9A-Za-z가-힣 ,]", "", arg).split(",") if x.strip()][:10]:
            print(f"## {q}\n- 구글: {te._suggest_google(q)}\n- 네이버: {te._suggest_naver(q)}")
        return 0
    if name == "krx":         # 12-17 깃허브에서 한국거래소(pykrx) 자료가 받아지나 - krx:360750,069500
        import subprocess
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "pykrx"], check=False)
        from pykrx import stock
        import datetime as _d
        end = _d.date.today().strftime("%Y%m%d"); start = (_d.date.today() - _d.timedelta(days=20)).strftime("%Y%m%d")
        for c in [x for x in re.sub(r"[^0-9,]", "", arg).split(",") if x][:5]:
            for nm, fn in (("시세·NAV", lambda: stock.get_etf_ohlcv_by_date(start, end, c)),
                           ("괴리율", lambda: stock.get_etf_price_deviation(start, end, c)),
                           ("추적오차", lambda: stock.get_etf_tracking_error(start, end, c)),
                           ("구성 종목", lambda: stock.get_etf_portfolio_deposit_file(c).head(5))):
                try:
                    df = fn()
                    print(f"## {c} {nm}: {len(df)}줄\n{df.tail(3).to_string()[:600]}")
                except Exception as e:
                    print(f"## {c} {nm}: 실패 {type(e).__name__}: {str(e)[:150]}")
        return 0
    if name == "gsc":         # 12-17 글·페이지별 구글 색인 판정 자세히 - gsc:all
        import gsc
        return gsc.main() if arg.strip() == "submit" else gsc.inspect_all()   # gsc:submit = 사이트맵·RSS 지금 다시 제출
    if name not in TOOLS:
        print(f"모르는 도구: {name} (가능: {', '.join(TOOLS)})")
        return 1
    arg = re.sub(r"[^A-Za-z0-9.,=^-]", "", arg)
    mod = __import__(TOOLS[name])
    if name == "div-dates":
        return mod.main(arg)
    return mod.main([x for x in arg.split(",") if x])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "") or 0)
