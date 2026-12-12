"""12-12 공개 글 Plotly 그래프 → 자체 그래프 바꾸기: 자료 그대로, 본문 그대로, 스크립트 한 번."""
import json
import re

from ondo.media import charts
from site_pages import ochart_migrate as om

SPEC = {"title": "달러 기준 vs 원화 기준", "kind": "bar", "unit": "%", "labels": ["SPY", "QQQ", "GLD"],
        "series": [{"name": "달러 기준", "values": [8.9, 7.1, -14.8]}, {"name": "S&P 원화", "values": [-1.4, -3.0, -22.9]}],
        "source": "Yahoo Finance"}


def _post():
    a = charts._plotly_html(SPEC)
    b = charts._plotly_html(dict(SPEC, kind="line", title="둘째"))
    return "<p>앞 문단 S&#038;P 500</p>" + a + "<h2>중간</h2>" + b + "<p>끝</p>"


def test_convert_keeps_data_and_text():
    c = _post()
    new, n, probs = om.convert(c)
    assert n == 2 and not probs
    assert "Plotly" not in new and "cdn.plot.ly" not in new
    assert new.count('class="o-ch-js"') == 1 and new.count('class="o-ch-data"') == 2
    assert om._outside(c) == om._outside(new)
    d = json.loads(re.search(r'class="o-ch-data">(.*?)</script>', new).group(1))
    assert d["labels"] == SPEC["labels"] and d["series"][1]["values"] == [-1.4, -3.0, -22.9] and d["unit"] == "%"
    assert "자료: Yahoo Finance" in new


def test_rerun_redraws_once():
    new, _, _ = om.convert(_post())
    again, n, probs = om.convert(new.replace("o-ch-js", "o-ch-js", 1))
    assert n == 2 and not probs and again.count('class="o-ch-js"') == 1
    assert om._outside(new) == om._outside(again)


def test_wp_amp_in_data():
    new, _, _ = om.convert(_post())
    wp = new.replace("S&P 원화", "S&#038;P 원화")
    again, n, probs = om.convert(wp)
    assert n == 2 and not probs and "S&P 원화" in again


def test_etf_candle_1136_backup():
    # 12-12: 옛 ETF 가격 그래프(Plotly 캔들+월봉/주봉 버튼) → 자체 캔들, 본문 그대로
    import os
    p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site_backup/posts/1136-etf-comparison-395160-0182r0-475300.json")
    c = json.load(open(p, encoding="utf-8"))["content"]
    new, n, probs = om.convert(c)
    assert n == 3 and not probs and "plot.ly" not in new and "initPlotly_" not in new
    assert new.count('"kind":"candle"') == 3 and new.count('class="o-ch-js"') == 1
    assert om._outside(c) == om._outside(new)
