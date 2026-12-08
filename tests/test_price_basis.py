"""12-08 498400: 국내(FDR)·미국(야후 기본) 종가 모두 수정주가 → '배당 재투자 기준'으로 적고, 시나리오가 배당을 또 더하지 않음."""
import re
import pathlib


def test_no_price_only_label():
    for p in ["ondo/writing/analysis.py", "ondo/etf/visuals.py"]:
        assert "배당 제외" not in pathlib.Path(p).read_text(encoding="utf-8"), p
