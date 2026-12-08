"""한국거래소(KRX) 정보데이터시스템의 'ETF 전종목 기본정보'(공식) - 기초지수·지수 회사·기초시장(국내/해외)·기초자산·상장일·총보수·과세유형.
12-08 사용자 '정확성이 가장 중요': 지금 국내/해외·세금 분류는 이름·지수 낱말로 추측(1136 반도체 ETF를 해외로 오분류) → 거래소 분류와 대조.
이 작업 환경은 KRX가 막혀 있어 시험은 깃허브 실행(site_pages=krx-etf:395160,0182R0)으로."""
_URL = "https://data.krx.co.kr/comm/bldAttendant/getJsonData.cmd"
_ROWS = None


def all_rows():
    global _ROWS
    if _ROWS is None:
        import requests
        r = requests.post(_URL, data={"bld": "dbms/MDC/STAT/standard/MDCSTAT04601", "locale": "ko_KR", "share": "1", "csvxls_isNo": "false"},
                          headers={"User-Agent": "Mozilla/5.0", "Referer": "https://data.krx.co.kr/contents/MDC/MDI/mdiLoader/index.cmd"},
                          timeout=30)
        r.raise_for_status()
        _ROWS = r.json().get("output") or []
    return _ROWS


def info(code):
    """6자리(또는 0182R0 같은 새 코드) → 거래소 원본 행(dict) 또는 None."""
    code = code.split(".")[0].upper()
    return next((x for x in all_rows() if str(x.get("ISU_SRT_CD", "")).upper() == code), None)


def main(codes):
    try:
        rows = all_rows()
    except Exception as e:
        print(f"❌ KRX 받기 실패: {type(e).__name__}: {e}")
        return 1
    print(f"KRX ETF 전종목 {len(rows)}개")
    for c in codes:
        print(f"== {c}: {info(c)}")
    return 0
