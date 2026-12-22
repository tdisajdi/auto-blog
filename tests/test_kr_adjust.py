"""12-22: 분배금 기록이 한쪽만 있는 두 ETF는 가격만으로 다시 비교(1658)."""
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site_pages"))
import kr_adjust  # noqa: E402


def test_price_only_common_window():
    a = pd.Series([50, 100, 60, 120], index=pd.to_datetime(["2023-01-02", "2024-01-02", "2024-12-30", "2025-01-02"]))
    b = pd.Series([200, 100, 300], index=pd.to_datetime(["2024-01-02", "2024-12-30", "2025-01-02"]))
    out = kr_adjust.price_only({"A": a, "B": b})
    assert "2024-01-02~2025-01-02" in out[0]
    assert "+20.0%, 최대 낙폭 -40.0%" in out[1] and "2024 -40.0%, 2025 +100.0%" in out[1]
    assert "+50.0%, 최대 낙폭 -50.0%" in out[2]
