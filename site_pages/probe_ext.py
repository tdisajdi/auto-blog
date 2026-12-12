"""외부 의존 점검(12-12): 네이버 모바일 지수 자료(코스피) 모양 보기. upload.py probe-ext로 수동 실행. 출력은 [probe-hex] 줄."""
import json

import requests

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}


def main():
    for u in ["https://m.stock.naver.com/api/index/KOSPI/basic",
              "https://m.stock.naver.com/api/index/KOSPI/price?pageSize=5&page=1",
              "https://m.stock.naver.com/front-api/external/chart/domestic/info?symbol=KOSPI&requestType=1&startTime=20261201&endTime=20261212&timeframe=day"]:
        try:
            r = requests.get(u, headers=UA, timeout=15)
            print("[probe-hex]", f"{u[30:90]} HTTP {r.status_code} {r.text[:700]}".encode().hex("."))
        except Exception as e:
            print(f"[probe] {u}: 실패 {type(e).__name__}")


if __name__ == "__main__":
    main()
