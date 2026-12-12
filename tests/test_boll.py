"""12-11 온도판 볼린저밴드 칸(ondo/boll.py) - 계산·탭·사실만 문장."""
import datetime
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site_pages"))
from ondo import boll


def _fake(years=12, seed=1):
    random.seed(seed)
    c, v, d = [], 100.0, datetime.date(2026, 12, 11) - datetime.timedelta(days=365 * years)
    while d <= datetime.date(2026, 12, 11):
        if d.weekday() < 5:
            v *= 1 + random.gauss(0.0003, 0.012)
            c.append((d.isoformat(), v))
        d += datetime.timedelta(1)
    return c, [1e6 * (0.5 + random.random()) for _ in c]


def _data():
    c, v = _fake()
    return {k: {tf: boll.stats(*boll.resample(c, v, tf), tf) for tf in boll.TFD} for k in ("spx", "kospi")}


def test_band_math():
    b = boll.bands([(str(i), 10.0 + (i % 2)) for i in range(25)])
    assert len(b) == 6 and abs(b[-1][2] - 10.5) < 1e-9 and abs(b[-1][3] - 11.5) < 1e-9   # 평균 10.5, 표준편차 0.5
    assert boll.rsi([float(i) for i in range(30)]) == 100.0


def test_resample_week_month():
    c, v = _fake(2)
    w, wv = boll.resample(c, v, "w")
    m, mv = boll.resample(c, v, "m")
    assert len(w) < len(c) / 4.5 and len(m) in (24, 25) and abs(sum(mv) - sum(v)) < 1
    assert w[-1] == c[-1] and m[-1] == c[-1]          # 마지막 봉 = 가장 최근 종가


def test_section_tabs_no_script_ko_en():
    import upload
    d = _data()
    for lang in ("ko", "en"):
        h = boll.section(d, lang)
        assert h.count('type="radio"') == 6 and "<script" not in h and not upload._amp_in_script(h)
        assert h.count('class="obb-p obb-p-') == 6 and h.count("<svg") == 6


def test_facts_only_no_prediction_words():
    d = _data()
    txt = boll.section(d, "ko") + boll.section(d, "en")
    for bad in ("매수 신호", "매도 신호", "반등할", "오를 것", "내릴 것", "사야", "팔아야", "기대됩니다", "buy signal", "will rise", "will fall", "should buy"):
        assert bad not in txt, bad
    assert "매수·매도 권유가 아닙니다" in txt and "not a recommendation" in txt


def test_ordinal_and_missing_data():
    assert [boll._ord(x) for x in (1, 2, 3, 11, 13, 21, 51)] == ["1st", "2nd", "3rd", "11th", "13th", "21st", "51st"]
    assert boll.section({}, "ko") == "" and boll.stats([("2026-01-01", 1.0)] * 30) is None


def test_fill_recent_naver_adds_missing_day():
    """12-12: 야후에 코스피 마지막 거래일이 없을 때 네이버 일봉으로 이어 붙임(거래량 단위는 겹치는 날 비율)."""
    from unittest import mock
    import pandas as pd
    tz = "Asia/Seoul"
    idx = pd.DatetimeIndex([pd.Timestamp(d, tz=tz) for d in ["2026-12-09", "2026-12-10"]])
    h = pd.DataFrame({"Close": [5260.88, 5351.09], "Volume": [404684000.0, 520664000.0]}, index=idx)
    text = '[["날짜"],\n["20261209", 1, 2, 3, 5260.88, 202342, 0.0],\n["20261210", 1, 2, 3, 5351.09, 260332, 0.0],\n["20261211", 5139.76, 5192.66, 5064.08, 5064.32, 213598, 0.0]]'
    resp = mock.Mock(status_code=200, text=text)
    yt = mock.Mock(); yt.history.return_value = h.iloc[:0]
    with mock.patch("requests.get", return_value=resp), mock.patch("yfinance.Ticker", return_value=yt):
        out = boll.fill_recent("^KS11", h)
        same = boll.fill_recent("^GSPC", h)
    assert [f"{i:%Y-%m-%d}" for i in out.index] == ["2026-12-09", "2026-12-10", "2026-12-11"]
    assert out["Close"].iloc[-1] == 5064.32
    assert abs(out["Volume"].iloc[-1] - 213598 * 2000) < 1
    assert len(same) == 2
    with mock.patch("requests.get", side_effect=OSError), mock.patch("yfinance.Ticker", return_value=yt):
        assert len(boll.fill_recent("^KS11", h)) == 2


def test_fill_recent_nan_close_row_counts_as_missing():
    from unittest import mock
    import pandas as pd
    idx = pd.DatetimeIndex([pd.Timestamp(d, tz="Asia/Seoul") for d in ["2026-12-10", "2026-12-11"]])
    h = pd.DataFrame({"Close": [5351.09, float("nan")], "Volume": [260332.0, 0.0]}, index=idx)
    text = '["20261210", 1, 2, 3, 5351.09, 260332, 0.0],\n["20261211", 1, 2, 3, 5064.32, 213598, 0.0]'
    yt = mock.Mock(); yt.history.return_value = h.iloc[:0]
    with mock.patch("requests.get", return_value=mock.Mock(status_code=200, text=text)), mock.patch("yfinance.Ticker", return_value=yt):
        out = boll.fill_recent("^KS11", h)
    assert out["Close"].tolist() == [5351.09, 5064.32]
