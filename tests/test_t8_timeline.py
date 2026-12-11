"""T8 연표 계산(인터넷 없이) - 사건 표·지금 낙폭·TOP 10·주간 압축."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from datetime import date, timedelta  # noqa: E402

from site_pages import t8_timeline as t8  # noqa: E402


def _series(points, start="2007-01-01", end="2012-12-31"):
    """(날짜, 값) 꺾은선을 영업일마다 채움."""
    pts = [(date.fromisoformat(d), v) for d, v in points]
    out, d = [], date.fromisoformat(start)
    while d <= date.fromisoformat(end):
        if d.weekday() < 5:
            for (a, va), (b, vb) in zip(pts, pts[1:]):
                if a <= d <= b:
                    out.append((d.isoformat(), va + (vb - va) * (d - a).days / max(1, (b - a).days)))
                    break
        d += timedelta(days=1)
    return out


S = _series([("2007-01-01", 100), ("2007-10-09", 150), ("2009-03-09", 60), ("2012-06-01", 151), ("2012-12-31", 160)])


def test_down_event_peak_trough_recovery():
    e = dict(d="2008-09", end="2009-03", up=False)
    r = t8.event_stats(S, e)
    assert r["from"] == "2007-10-09" and r["to"] == "2009-03-09"
    assert r["pct"] == -60.0 and r["took"].startswith("약 17")
    assert r["rec"] and r["rec_date"] > "2012-05"


def test_before_data_and_up_event():
    assert t8.event_stats(S, dict(d="2006-05", end=None, up=False)) is None
    u = t8.event_stats(S, dict(d="2009-03", end=None, up=True))
    assert u["from"] == "2009-03-09" and u["pct"] > 0


def test_now_top_weekly():
    n = t8.now_stats(S)
    assert n["dd"] == 0.0 and n["high_date"] == S[-1][0]
    top = t8.top_moves(S)
    assert len(top) == 10 and top[0]["f"] <= top[-1]["f"]
    f0, vals = t8.weekly(S)
    assert date.fromisoformat(f0).weekday() == 4 and len(vals) > 300


def test_page_builds_with_no_sample_marks():
    data = {"raw": {k: dict(S) for k in ["spx", "n225", "kospi", "dax", "usdkrw"]}, "src_status": {}, "fetched": "x"}
    c = t8.compute(data)
    h = t8.build_html(c)
    assert "SAMPLE" not in h and "○" not in h and 'id="t8-data"' in h
    assert h.count('class="t8-mini"') == len(t8.EVENTS) and "이때 자료 없음" in h   # 1987 등은 자료 전


def test_twin_table_offline():
    """쌍둥이 비교표: 거래대금 1억 미만 뺌·환헤지 따로·보수 원화 계산·판단 낱말 없음."""
    from site_pages import twin_table as tw
    g = [{"code": "360750", "name": "TIGER 미국S&P500", "price": 100, "nav": 99.9, "r3m": 5.0, "amount": 5e10, "marcap": 9e4, "fee": 0.07, "index": "S&P 500"},
         {"code": "379800", "name": "KODEX 미국S&P500", "price": 100, "nav": 100.1, "r3m": 4.9, "amount": 2e10, "marcap": 4e4, "fee": 0.0099, "index": "S&P 500 Total Return Index"},
         {"code": "448290", "name": "TIGER 미국S&P500(H)", "price": 100, "nav": 100, "r3m": 3.0, "amount": 3e9, "marcap": 3e3, "fee": 0.05, "index": "S&P 500"},
         {"code": "000002", "name": "KODEX 미국S&P500헬스케어", "price": 1, "nav": 1, "r3m": 1, "amount": 5e9, "marcap": 9e5, "fee": 0.25, "index": "S&P Health Care Select Sector Index(Price Return)"},
         {"code": "000003", "name": "TIME 미국S&P500액티브", "price": 1, "nav": 1, "r3m": 1, "amount": 5e9, "marcap": 9e5, "fee": 0.8, "index": "S&P 500"},
         {"code": "000001", "name": "작은 S&P500", "price": 100, "nav": 100, "r3m": 1.0, "amount": 5e7, "marcap": 10, "fee": 0.5, "index": "S&P 500"}]
    c = {"groups": {"S&P500": g}, "fetched": "2026-12-11 05:00 UTC"}
    rows = tw.rows_for(c, "S&P500")
    assert [x["code"] for x in rows] == ["360750", "379800", "448290"] and rows[0]["fee_won"] == 7000
    h = tw.build_html(c, "S&P500", "S&P500")
    assert "환헤지" in h and "작은" not in h and "헬스케어" not in h and "액티브</" not in h and "6,010원" in h
    assert not any(w in h for w in ("추천", "적합", "유리", "저렴"))


def test_twin_publish_one_page(monkeypatch, tmp_path):
    # 12-11 하루 1쪽씩: publish-<slug 앞부분>은 그 페이지만 공개
    import site_pages.twin_table as t, site_pages.upload as u
    row = lambda g, i: {"code": str(i), "name": f"{g} {i}", "price": 100, "nav": 100, "r3m": 1.0, "amount": 5e9, "marcap": 9e4, "fee": 0.1, "index": t.CORE[g]}
    c = {"groups": {g: [row(g, i) for i in range(3)] for g in t.CORE}, "fetched": "2026-12-11 05:00 UTC"}
    monkeypatch.setattr(t, "collect", lambda: c)
    monkeypatch.setattr(t, "ROOT", str(tmp_path)); (tmp_path / "lab").mkdir()
    calls = []
    monkeypatch.setattr(u, "upsert_page", lambda p, m: (calls.append((p["slug"], m)) or (True, "ok")))
    t.main("publish-nasdaq100")
    assert calls == [("nasdaq100-etf-compare", "publish")]


def test_t8_short_shock_window():
    # 12-11: 끝 날짜 없는 하락은 앞뒤 3개월만 - 5개월 뒤 더 낮은 날(2024-12)이 섞이지 않게
    from site_pages.t8_timeline import event_stats
    s = [("2024-03-04", 120.0), ("2024-07-11", 100.0), ("2024-08-05", 80.0), ("2024-09-02", 95.0), ("2024-12-09", 70.0)]
    r = event_stats(s, {"d": "2024-08", "end": None, "up": False})
    assert r["from"] == "2024-07-11" and r["to"] == "2024-08-05" and r["pct"] == -20.0


def test_t8_runner_has_no_ampersand():
    # 12-11: 워드프레스가 본문 스크립트의 &를 &#038;로 바꿈 → 실제로 실행되는 스크립트(실행기)엔 & 글자가 없어야 함
    from site_pages.t8_timeline import RUNNER, SCRIPT
    assert "&" not in RUNNER and SCRIPT.startswith("<script>")


def test_upload_refuses_amp_in_script():
    from site_pages.upload import _amp_in_script, upsert_page
    assert _amp_in_script("<script>if(a&&b)x()</script>") and not _amp_in_script('<script type="text/plain" id="x">a&&b</script><script>y()</script>')
    ok, msg = upsert_page({"slug": "s", "title": "t", "html": "<script>a&&b</script>"}, "draft")
    assert not ok and "&#038;" in msg
    from site_pages.t8_timeline import build_html  # 연표 실제 본문은 통과해야 함
    import json, os
    c = json.load(open(os.path.join(os.path.dirname(__file__), "..", "lab", "t8_timeline.json"), encoding="utf-8"))
    assert not _amp_in_script(build_html(c))
