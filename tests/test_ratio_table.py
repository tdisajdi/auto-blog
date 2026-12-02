"""12-02 대형주 비율표(IDEAS 14): 인터넷 없이 표 만들기만 시험."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def test_build_html():
    from site_pages import ratio_table as rt
    rows = [
        {"ticker": "NVDA", "ko": "엔비디아", "market": "us", "cap": 3e12, "growth": 100.0, "growth_span": "2023~2026",
         "margin": 60.4, "year": 2026, "pe": 16.4, "mdd": -66.3, "vs_high": -34.5, "since": 2020,
         "rets": {"1": [-12.7, 9.8], "3": [300.0, 60.0]}, "asof": "2026-12-01"},
        {"ticker": "AAPL", "ko": "애플", "market": "us", "cap": 4e12, "growth": 2.0, "growth_span": "2022~2025",
         "margin": 31.0, "year": 2025, "pe": 30.0, "mdd": -33.0, "vs_high": -5.0, "rets": {"1": [5.0, 9.8]}, "asof": "2026-12-01"},
        {"ticker": "005930.KS", "ko": "삼성전자", "market": "kr", "cap": 5e14, "growth": 3.0, "growth_span": "2022~2025",
         "margin": 10.0, "year": 2025, "mdd": -40.0, "vs_high": -10.0, "rets": {"1": [20.0, 15.0]}, "asof": "2026-12-01"},
    ]
    h = rt.build_html({"rows": rows, "links": {"애플": "https://ondo99.com/2026/11/21/apple"}})
    assert h.index("애플") < h.index("엔비디아")                 # 시가총액 큰 순
    assert "+100.0% (23~26)" in h and "60.4% (2026)" in h and "16.4배" in h
    assert '<a href="https://ondo99.com/2026/11/21/apple">애플</a>' in h
    assert "(비교) S&amp;P 500 ETF(SPY)" in h and "+9.8%" in h
    assert "한국 회사 PER은" in h and "(비교) KODEX 200" in h
    kr = h[h.index("한국 상장 대형주"):h.index("이 표를 읽는 법")]
    assert ">PER<" not in kr and ">PER<" in h[:h.index("한국 상장 대형주")]
    assert "2026-12-01 종가 기준" in h and "-66.3% (2020~)" in h and "금융회사는" in h
    for bad in ("저평가", "싸다", "추천", "매수하"):
        assert bad not in h.replace("매수·매도를 권유하지", "")
