"""S2 살아 있는 글 '최신 숫자' 칸(ondo/living.py) - 글 쓴 날 값 읽기·영어 순자산·가격 줄·실어 보내는 div."""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ondo import living  # noqa: E402

ROOT = living.ROOT


def test_873_wrote_values_match_body_table():
    w = living.wrote_for("873")
    assert w["date"] == "2026-11-21"
    v, q = w["tickers"]["VOO"], w["tickers"]["QQQ"]
    assert (v["fee"], v["aum"], v["mdd"], v["chg5y"], v["yield"], v["chg1y"], v["basis"]) == \
        ("0.03%", "1조 7,357억 달러", "-25.41%", "+58.6%", "1.17%", "+6.09%", "price")
    assert (q["fee"], q["aum"], q["mdd"], q["chg5y"]) == ("0.18%", "4,638억 달러", "-35.54%", "+57.0%")
    body = open(os.path.join(ROOT, "lab", "translate", "873.ko.html"), encoding="utf-8").read()
    for s in ("0.03%", "1조 7,357억 달러", "-25.41%", "+58.6%", "1.17%", "0.18%", "4,638억 달러", "-35.54%", "+57.0%", "0.51%"):
        assert s in body, s


def test_aum_en():
    assert living.aum_en("1조 7,357억 달러") == "$1.74T"
    assert living.aum_en("4,638억 달러") == "$464B"
    assert living.aum_en("20조 2,350억 원") == "₩20.23T"
    assert living.aum_en("정보 없음") is None


def test_price_rows_and_short_history():
    idx = pd.bdate_range("2020-01-01", "2026-12-16")
    c = pd.Series(np.linspace(100, 200, len(idx)), idx)
    c.iloc[len(c) // 2] = 50                     # 한 번 크게 빠짐 → 낙폭
    r = living.price_rows(c)
    assert r["chg1y"].startswith("+") and r["chg5y"].startswith("+") and r["mdd"].startswith("-")
    short = c[c.index > "2025-06-01"]           # 상장 1.5년: 5년 변화는 못 잼
    assert living.price_rows(short)["chg5y"] is None


def test_payload_rows_and_stale_div():
    w = living.wrote_for("873")
    p = living.payload("873", w, {}, "2026-12-17", "stale", {"chg1y": "price", "chg5y": "total", "mdd": "price"}, {"QQQ": ["chg1y"]})
    keys = [r["k"] for r in p["rows"]]
    assert keys == ["chg1y", "chg5y", "mdd", "fee", "aum", "yield"]
    assert [r["k"] for r in p["rows"] if r.get("m")] == ["chg1y", "mdd"]     # 휴대폰 첫 화면 2줄
    assert p["src"].startswith("Yahoo Finance(가격 변화 1년·최대 낙폭(5년) 배당 빼고 가격만, 가격 변화 5년 배당 재투자)"), p["src"]
    assert p["rows"][0]["wrote"] == ["+6.09%", None]          # 안 맞는 줄의 글 쓴 날 값은 뺌
    d = living.div({"873": p, "1036": p}, "2026-12-17")
    assert d.startswith('<div id="ondo-living-data" hidden data-json="') and "<" not in d[50:-6]
    assert json.loads(__import__("html").unescape(d.split('data-json="')[1].rsplit('"', 1)[0]))["posts"]["1036"]["post"] == "873"


def test_theme_reads_living_data_and_shares_board_fetch():
    s = open(os.path.join(ROOT, "theme", "templates", "single.html"), encoding="utf-8").read()
    assert 'id="ondo-living-data"' in s and "window.__obP" in s
    assert s.index("7b) 최신 숫자 칸") < s.index("8) 오른쪽 계기판")
    css = open(os.path.join(ROOT, "theme", "ondo.css"), encoding="utf-8").read()
    assert ".o-ln-x" in css and ".o-ln-more" in css
    conf = json.load(open(living.CONF, encoding="utf-8"))
    assert conf["posts"] == {"873": 1036}


def test_match_basis_picks_row_basis_and_drops_unmatched():
    idx = pd.bdate_range("2020-01-01", "2026-12-16")
    pr = pd.Series(np.linspace(100, 150, len(idx)), idx)
    tot = pr * np.linspace(1, 1.1, len(idx))
    bp = living.price_rows(living._cut(pr, "2026-11-21"))
    bt = living.price_rows(living._cut(tot, "2026-11-21"))
    b, d = living.match_basis({"price": pr, "total": tot}, "2026-11-21",
                              {"chg1y": bp["chg1y"], "chg5y": bt["chg5y"], "mdd": "-50.00%"}, "price")
    assert b == {"chg1y": "price", "chg5y": "total", "mdd": "price"} and d == ["mdd"]
