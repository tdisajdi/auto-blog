"""12-01 G20 재정 한 페이지: 온도(백분위 평균) 계산·방향·표 만들기(인터넷 없이)."""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from site_pages import fiscal_g20 as f


def test_percentile_direction():
    others = list(range(100))
    assert f.percentile(99, others, +1) > 95          # 빚 많음 = 극단
    assert f.percentile(0, others, -1) > 95           # 외환보유액 적음 = 극단
    assert f.percentile(5, others[:10], +1) is None    # 나라가 너무 적으면 안 냄


def test_compute_and_html():
    random.seed(1)
    year = 2025
    world = [f"X{i:02d}" for i in range(60)]
    series = {}
    for key, *_ in f.IND:
        d = {c: {year: random.uniform(0, 100), year - 10: random.uniform(0, 100)} for c in world}
        for iso, *_ in f.G20:
            d[iso] = {year: random.uniform(0, 100), year - 10: 50.0}
        series[key] = d
    series["debt"]["JPN"][year] = 1000.0          # 가장 많은 빚
    del series["reserves"]["ARG"]                 # 자료 없는 칸
    rows = f.compute(series, year)
    assert len(rows) == 19 and rows[0]["temp"] >= rows[-1]["temp"]
    jp = next(r for r in rows if r["iso"] == "JPN")
    assert jp["pcts"]["debt"] >= 98
    h = f.build_html({"year": year, "rows": rows})
    assert "G20 · FISCAL TEMPERATURE" in h and "자료 없음" in h and "2015년과의 차이" in h
    assert "AAA" not in h and "위험하다는 판정은 아닙니다" in h and "코드가" not in h
    assert 'style="' not in h.split("<script>")[0]          # L30: 인라인 색·모양 없이 theme 클래스만
    assert h.count('<tr id="g-r-') == 19 and h.count('<li id="g-l-') == 19 and h.count('class="g-dot') == 19
    assert "정부부채 비율이 가장 높은 3나라</b>: 일본" in h
