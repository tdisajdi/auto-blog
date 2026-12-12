"""12-12 자체 움직이는 그래프(ochart): 바깥 스크립트 없이 도트 모양·움직임을 낸다."""
from ondo.media import ochart


def _spec(kind):
    return {"kind": kind, "title": "주당 배당금", "unit": "$", "labels": ["2020", "2021", "2022"],
            "series": [{"name": "SCHD", "values": [0.68, 0.75, 0.85]}], "source": "Yahoo Finance"}


def test_chart_html_shape():
    h = ochart.chart_html(_spec("line"))
    for need in ('class="ondo-chart o-chart"', "o-px-tag", "o-ch-data", "o-ch-js", "전체 보기"):
        assert need in h
    assert "Plotly" not in h and "cdn" not in h.lower()


def test_script_has_no_ampersand():
    # 워드프레스가 &를 &#038;로 바꾸므로 스크립트 본문·실행기에 &가 없어야 한다
    assert "&" not in ochart.SCRIPT and "&" not in ochart.RUNNER


def test_bad_spec_empty():
    assert ochart.chart_html({"kind": "pie"}) == ""


def test_script_has_no_korean():
    # 12-12: 영어판 검사(translate.py)가 '번역에 한글이 남음'으로 멈추지 않게 - 스크립트 본문에 한글 없음
    import re
    assert not re.search(r"[가-힣]", ochart.BODY + ochart.RUNNER)
