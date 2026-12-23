"""2026-11-11: 사이트 기본 페이지 올리기 - 파일 머리(slug·title) 읽기, 운영자 주석 빼기, 같은 주소면 바꾸고 없으면 새로(type=page), 기본 비공개."""
import sys, os; os.chdir(sys.argv[1]); sys.path.insert(0, sys.argv[1])
sys.path.insert(0, os.path.join(sys.argv[1], "site_pages"))
import upload as up
pages = {p["slug"]: p for p in up.load_pages()}
assert set(pages) == {"about-ondo", "contact", "disclaimer", "privacy-policy"}, pages.keys()
assert "운영자 확인 필요" not in pages["about-ondo"]["html"] and "<!--" not in pages["about-ondo"]["html"]
assert "[contact-form" in pages["contact"]["html"] and "금융 전문가가 아닙니다" in pages["about-ondo"]["html"]
assert "증권사" not in pages["about-ondo"]["html"]          # 확인 안 된 이력은 쓰지 않음
assert "AI" not in pages["about-ondo"]["html"] and "사실 대조" in pages["about-ondo"]["html"]   # 11-11 사용자 결정: AI 언급은 빼고 사실만(1번)
import blog_engine as be
be.WP_OAUTH_TOKEN, be.WP_SITE_ID = "t", "1"
calls = []
class R:
    def __init__(s, code, js): s.status_code, s._j, s.text = code, js, ""
    def json(s): return s._j
class S:
    def __init__(s, exists): s.exists = exists
    def get(s, url, **k): calls.append(("get", url)); return R(200, {"ID": 7, "type": "page"}) if s.exists else R(404, {})
    def post(s, url, data=None, **k): calls.append(("post", url, data)); return R(200, {"ID": 7, "status": data["status"], "URL": "u"})
ok, msg = up.upsert_page(pages["about-ondo"], "draft", S(False))
assert ok and calls[-1][1].endswith("/posts/new/") and calls[-1][2]["type"] == "page" and calls[-1][2]["status"] == "draft", calls[-1]
ok, msg = up.upsert_page(pages["about-ondo"], "draft", S(True))
assert ok and calls[-1][1].endswith("/posts/7") and "바꿈" in msg, (calls[-1], msg)
# 11-11 사고 재발 방지: 같은 주소의 '공개' 페이지는 건드리지 않음
class SP(S):
    def get(s, url, **k): calls.append(("get", url)); return R(200, {"ID": 1, "type": "page", "status": "publish", "URL": "u"})
n = len(calls); ok, msg = up.upsert_page(pages["about-ondo"], "draft", SP(True))
assert not ok and "건드리지 않음" in msg and not any(c[0] == "post" for c in calls[n:]), (msg, calls[n:])
assert up.main("public") == 1
print("site pages ok")
# 11-11: 온도판 시제품 - 1년 범위 위치 계산, 사실 묘사, 카드·계산 방법 들어감, 권유 말 없음
import pandas as pd
from ondo import board
idx = pd.bdate_range("2025-11-10", periods=250)
st = board.card_stats(pd.Series([100.0 + i * 0.2 for i in range(249)] + [160.0], index=idx))
assert st["pos"] == 100 and st["lo"] == 100.0 and abs(st["w1"] - (160 / 148.8 - 1) * 100) < 1e-6 and board.band(st["pos"]) == "지난 1년 중 아주 높은 편", st
st2 = board.card_stats(pd.Series([100.0] * 125 + [200.0] * 124 + [150.0], index=idx))
assert st2["pos"] == 50 and board.band(50) == "지난 1년 중간쯤"
assert board.card_stats(pd.Series([1.0] * 10)) is None
pg = board.render([(board.ITEMS[0], st)], "2026-11-11")
assert "100<b class=\"obp-deg\">°</b>" in pg and "계산 방법" in pg and "1년 최저" in pg and "/disclaimer" in pg
assert not any(w in pg for w in ("매수", "매도", "추천", "사세요", "적기")), pg
assert pg.count("<i class=\"obp-c") == 20 and pg.count("obp-c is-now\"") == 1 and "<h2>" not in pg   # 11-12 픽셀 막대 20칸, 제목 중복 없음
print("board ok")

# 11-12 백로그 21·31) 초안 종합 온도 띠 지우기 / 비공개 글 링크 찾기
from site_pages.drafts_fix import strip_market_temp, find_private_links
TEMP = ('<div class="ondo-thermo" style="x"><span>ONDO MARKET TEMP</span> <strong>51°</strong> '
        '<span>(변동성 64°)</span> <span>· 자체 지표</span></div>\n')
OTHER = '<div class="ondo-thermo"><b>다른 상자</b></div>'
new, n = strip_market_temp(TEMP + "<p>본문</p>" + OTHER)
assert n == 1 and new == "<p>본문</p>" + OTHER, new
assert strip_market_temp("<p>없음</p>") == ("<p>없음</p>", 0)
items = [
    {"ID": 1, "slug": "pub", "status": "publish", "title": "공개", "content": '<a href="https://ondo99.com/?p=2">a</a> <a href="https://ondo99.com/etf/">허브</a> <a href="https://example.com/?p=2">밖</a>'},
    {"ID": 2, "slug": "dr", "status": "draft", "title": "초안", "content": '<a href="https://ondo99.com/pub/">b</a> <a href="https://ondo99.com/dr/">c</a>'},
]
rep = find_private_links(items)
assert [(r["ID"], r["status"]) for r in rep] == [(1, "publish"), (2, "draft")], rep
assert rep[0]["links"] == [["https://ondo99.com/?p=2", "draft", 2]] and rep[1]["links"] == [["https://ondo99.com/dr/", "draft", 2]], rep
# 11-18: 목록 카드 요약 - 제목 아래 숨김 설명 먼저, 없으면 목차 상자를 뺀 첫 소개 문단
import blog_engine as _be
_h1 = '<h1>T</h1>\n<!-- 로슈의 유방암 신약이 FDA 승인을 받았습니다. 임상 수치를 정리했습니다. -->\n<div style="x"><h2>📑 핵심 목차</h2><ul><li>a</li></ul></div><p>본문 첫 문단입니다 아주 길게 씁니다 한글이 스무 자를 넘어야 합니다.</p>'
assert _be.make_excerpt(_h1).startswith("로슈의 유방암 신약이"), _be.make_excerpt(_h1)
_h2 = '<h1>T</h1><div style="x"><h2>📑 핵심 목차</h2><ul><li>목차 항목 하나 둘 셋 넷 다섯 여섯 일곱 여덟</li></ul></div><p>짧음</p><p>천연가스 가격이 한 달 새 8% 올랐습니다. 1년 범위에서 어디쯤인지 봅니다.</p>'
assert _be.make_excerpt(_h2).startswith("천연가스 가격이"), _be.make_excerpt(_h2)
print("drafts_fix ok")

# 11-12) 온도판이 공개 전이면 머리·바닥·첫 화면의 온도판 링크는 '준비 중' 표시(방문자 404 막기)
sys.path.insert(0, sys.argv[1])
from site_pages import theme_push as tp
html = '<a class="o-nav-board" href="https://ondo99.com/ondo-board/">BOARD</a><a href="https://ondo99.com/ondo-board/">온도판</a><a href="https://ondo99.com/etf/">ETF</a>'
out = tp.board_links(html, live=False)
assert "ondo-board" not in out and "BOARD SOON" in out and "온도판 (준비 중)" in out and 'href="https://ondo99.com/etf/"' in out, out
assert tp.board_links(html, live=True) == html
print("board soon ok")

# 11-12) 온도판 매일 갱신: 본문만 보내고 공개 여부는 그대로(status를 보내지 않음), 페이지 없으면 아무것도 안 함
class SR:
    def __init__(s, st): s.st = st; s.posted = []
    def get(s, url, **k): return R(200, {"ID": 353, "type": "page", "status": s.st}) if s.st else R(404, {})
    def post(s, url, data=None, **k): s.posted.append(data); return R(200, {"ID": 353, "status": s.st})
sr = SR("publish"); ok, msg = up.refresh_page({"slug": "ondo-board", "html": "<p>새 숫자</p>"}, sr)
assert ok and sr.posted == [{"content": "<p>새 숫자</p>"}], (msg, sr.posted)
sr = SR("publish"); ok, msg = up.refresh_page({"slug": "sp500-etf-compare", "title": "새 제목", "html": "x", "retitle": True}, sr)   # 12-23 비교표 제목
assert ok and sr.posted == [{"content": "x", "title": "새 제목"}], (msg, sr.posted)
sr = SR(None); ok, msg = up.refresh_page({"slug": "ondo-board", "html": "x"}, sr)
assert not ok and sr.posted == [], msg
print("board refresh ok")

# 11-12) 3년·5년 위치: 5년 자료면 둘 다, 1년 자료면 없음(None) / 1년 값은 최근 1년만으로 계산
idx5 = pd.bdate_range("2021-11-12", "2026-11-12")
vals = [200.0 if i < 300 else 100.0 + (i % 50) for i in range(len(idx5))]
vals[-1] = 150.0
st5 = board.card_stats(pd.Series(vals, index=idx5))
assert st5["long"][5] == 50 and st5["long"][3] is not None and st5["hi"] < 200, st5   # 1년 최고에 5년 전 200이 섞이지 않음
assert st["long"] == {3: None, 5: None}, st["long"]
pg5 = board.render([(board.ITEMS[0], st5)], "x")
assert "3Y" in pg5 and "5Y" in pg5 and pg5.count('<i class="obp-m') == 40, pg5.count('<i class="obp-m')
assert "<div class=\"obp-mrow" not in board.render([(board.ITEMS[0], st)], "x")
print("board 3y 5y ok")

# 11-12) 글 소제목 장식: 아이콘 고르기 규칙 / CSS에 8개 아이콘 / JS에 '&' 없음(o-toc-js 안에서 실행)
sys.path.insert(0, os.path.join(sys.argv[1], "theme"))
import icons
assert [icons.pick(t) for t in ("분기 배당의 흐름과 최근 변화", "비용, 환율 및 세금 구조의 모든 것", "자주 묻는 질문", "정리", "투자 대상과 기간별 수익 및 최대 낙폭", "원/달러 환율 1년 흐름", "숫자로 보는 개념")] == ["coin", "tax", "faq", "flag", "risk", "fx", "info"]
css = tp.css_block()
assert all(f'[data-ic="{k}"]' in css for k in icons.SIL) and "--h3-line" in css and 'height:1px"] { display: none' in css
assert "&" not in icons.js() and "data-ic" in tp.fill("{{ICON_JS}}")
print("h3 icons ok")

# 11-21 주간 성적표: GA4 줄 → 앞 주 비교 표
from site_pages import weekly_report as _wr
_now = _wr.rows_of({"rows": [{"dimensionValues": [{"value": "/a/"}], "metricValues": [{"value": "10"}, {"value": "30.4"}, {"value": "5"}]},
                             {"dimensionValues": [{"value": "/%EA%B0%80/"}], "metricValues": [{"value": "3"}, {"value": "100"}, {"value": "2"}]}]})
_ln = _wr.compare(_now, [("/a/", [4, 10, 2])])
assert _ln[0] == {"page": "/a/", "views": 10, "prev_views": 4, "avg_sec": 30, "sessions": 5} and _ln[1]["page"] == "/가/", _ln
assert "| /a/ | 10 | 4 | 30 |" in _wr.render(_ln, 13, 4, [("South Korea", [7])], "", "x")
print("weekly report ok")

# 11-22 세금·계좌 숫자와 날짜 페이지: 법령 링크·확인 못 한 것·권유 없음
from site_pages import tax_numbers as _tn
_b = _tn.build_html()
assert _b.count("law.go.kr") >= 20 and "아직 확인 못 한 것" in _b and "권하지 않습니다" in _b
assert "5월 1일부터 5월 31일" in _b and "22%" in _b and "15.4%" in _b and "108만 원" in _b
assert not any(w in _b for w in ("추천", "사세요", "유리합니다"))
print("tax numbers ok")

# 11-22 IndexNow: 우리 사이트 주소만, 중복 제거, 키 위치 같은 호스트
from ondo import indexnow as _ix
_b = _ix.payload(["https://ondo99.com/a/", "https://ondo99.com/a/", "https://evil.com/x", None])
assert _b["urlList"] == ["https://ondo99.com/a/"] and _b["keyLocation"] == "https://ondo99.com/" + _ix.KEY + ".txt"
class _R:
    status_code = 202; text = ""
_ok, _m = _ix.submit(["https://ondo99.com/a/"], post=lambda u, json, timeout: _R())
assert _ok and "202" in _m
assert _ix.submit(["https://evil.com/x"])[0] is False
_php = open("wp_plugin/ondo-polylang-rest/ondo-polylang-rest.php", encoding="utf-8").read() if __import__("os").path.exists("wp_plugin") else _ix.KEY
assert _ix.KEY in _php
print("indexnow ok")

# 11-22 원칙 L9: 수동 실행 스크립트가 깃허브 표현식 길이 제한(21000)에 가까워지면 실패 - 깨졌던 판 20,679자, 11-22 정상 17,128자(들여쓰기 포함)
import os as _os
_wf = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", ".github", "workflows", "publish.yml")
for _cand in (_wf, "/home/user/auto-blog/.github/workflows/publish.yml"):
    if _os.path.exists(_cand):
        _t = open(_cand, encoding="utf-8").read()
        _a = _t.find("      - name: 수동 실행"); _b = _t.find("      - name: 상태 파일 커밋", _a)
        assert _a > 0 and _b > _a and (_b - _a) < 19000, f"수동 실행 스크립트 {_b - _a}자 - 19,000자 넘음(깃허브 제한 21000 위험 - 깨졌던 판 20,679자, 백로그 107: 분기를 파이썬으로 옮기기)"
        print("workflow length ok", _b - _a)
        break
