"""12-12 ETF 가격 그래프가 자체 캔들(Plotly 없음)로 나오는지 - 가짜 가격으로."""
import sys, os; os.chdir(sys.argv[1]); sys.path.insert(0, sys.argv[1])
import numpy as np
import pandas as pd

from ondo.etf import visuals as v


class T:
    def __init__(self, *a):
        pass

    def history(self, period="5y"):
        idx = pd.date_range("2023-01-02", periods=500, freq="B", tz="Asia/Seoul")
        c = 10000 + np.cumsum(np.random.default_rng(1).normal(0, 50, 500))
        return pd.DataFrame({"Open": c, "High": c + 80, "Low": c - 80, "Close": c + 10, "Volume": 1}, index=idx)


v.yf.Ticker = T
h = v._create_widget_html("069500.KS", {"name": "KODEX 200"}, "margin:0;", 1400.0)
assert 'class="ondo-chart o-chart"' in h and '"kind":"candle"' in h, h[:300]
assert "plot.ly" not in h and "Plotly" not in h and "o-ch-js" not in h     # 스크립트는 etf_auto가 한 번만
assert '"name":"월봉"' in h and '"name":"주봉"' in h
print("etfcandle ok")
