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
    if name == "gsc":         # 12-17 글·페이지별 구글 색인 판정 자세히 - gsc:all
        import gsc
        return gsc.inspect_all()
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
