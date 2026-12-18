"""12-18 S1 인용 줄: 표를 만드는 코드가 data-cite를 넣고, 페이지 틀이 그 표에만 CSV·인용·그림 카드 줄을 붙임."""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def test_twin_and_ratio_have_cite():
    from site_pages import twin_table as tw, ratio_table as rt
    g = [{"code": "1", "name": "A S&P500", "price": 100, "nav": 100, "r3m": 1.0, "amount": 5e10, "marcap": 9e4, "fee": 0.07, "index": "S&P 500"},
         {"code": "2", "name": "B S&P500(H)", "price": 100, "nav": 100, "r3m": 1.0, "amount": 5e10, "marcap": 9e4, "fee": 0.07, "index": "S&P 500"}]
    h = tw.build_html({"groups": {"S&P500": g}, "fetched": "2026-12-11 05:00 UTC"}, "S&P500", "S&P500")
    assert h.count('data-cite-date="2026-12-11"') == 2 and 'data-cite-name="S&amp;P500 ETF 비교 - 환율 영향을 줄인 상품"' in h
    rows = [{"ticker": "AAPL", "ko": "애플", "market": "us", "cap": 4e12, "growth": 2.0, "growth_span": "2022~2025", "margin": 31.0,
             "year": 2025, "pe": 30.0, "mdd": -33.0, "vs_high": -5.0, "rets": {"1": [5.0, 9.8]}, "asof": "2026-12-01"}]
    r = rt.build_html({"rows": rows, "links": {}})
    assert 'data-cite-name="미국 상장 대형주 실적·PER 비교" data-cite-date="2026-12-01"' in r and 'data-cite-sign="6,7,8"' in r


def test_page_template_and_hub():
    t = open(os.path.join(ROOT, "theme", "templates", "page.html"), encoding="utf-8").read()
    assert 'id="o-cite-js"' in t and "[data-cite-date]" in t and "o-cite-csv" in t
    assert ".o-cite-bar" in open(os.path.join(ROOT, "theme", "ondo.css"), encoding="utf-8").read()
    from site_pages import data_hub as dh
    h = dh.render()
    assert all(f"{s}/#o-cite-csv" in h for s in dh.CITE) and h.count('class="dh-cite"') == len(dh.CITE)
    slugs = {s for s, _, _ in dh.TABLES}
    assert dh.CITE <= slugs


def test_patch_unknown_field_stops(monkeypatch, tmp_path):
    """12-18 1595: 모르는 field(body)는 조용히 빠지지 않고 멈춤."""
    import json, types, sys as _s
    from site_pages import patch_post as pp
    d = tmp_path / "lab" / "patches"; d.mkdir(parents=True)
    (d / "9.json").write_text(json.dumps([{"old": "a", "new": "", "field": "body"}]), encoding="utf-8")
    monkeypatch.setattr(pp, "ROOT", str(tmp_path))
    class R:
        ok = True
        def json(self): return {"ID": 9, "status": "draft", "content": "a", "URL": "u", "title": "t"}
    monkeypatch.setitem(_s.modules, "requests", types.SimpleNamespace(get=lambda *a, **k: R(), post=lambda *a, **k: (_ for _ in ()).throw(AssertionError("올리면 안 됨"))))
    monkeypatch.setitem(_s.modules, "blog_engine", types.SimpleNamespace(WP_OAUTH_TOKEN="x", WP_SITE_ID="1"))
    assert pp.main("9") == 1
