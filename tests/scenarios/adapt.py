import os, sys, json, types
os.chdir(sys.argv[1]); sys.path.insert(0, sys.argv[1])
import pandas as pd
import topic_engine as te
# 11-12: 구글 뉴스가 일시 막히면(503) 한 번 더 시도, 404 같은 건 바로 포기
class _R:
    def __init__(s, code, body=b"<rss><channel><item><title>t</title><link>l</link></item></channel></rss>"): s.status_code, s.content = code, body
    def raise_for_status(s):
        if s.status_code >= 400:
            import requests as _rq; raise _rq.HTTPError(response=s)
_seq = []
_rg, _sl = te.requests.get, te.time.sleep
te.time.sleep = lambda x: None
te.requests.get = lambda *a, **k: _seq.pop(0)
_seq[:] = [_R(503), _R(200)]; assert te.google_news("q")[0]["title"] == "t" and not _seq
_seq[:] = [_R(404), _R(200)]; assert te.google_news("q") == [] and len(_seq) == 1
te.requests.get, te.time.sleep = _rg, _sl
te.google_news=lambda q,n=5:[{"title":f"{q} 뉴스{i} <b>","url":f"http://n/{i}","source":"매체","date":""} for i in range(n)]
te.scrape_text=lambda u, limit=3000: "본문"*100
te.fetch_feed=lambda url,d=3:[{"title":"FDA approves new drug X","url":"http://f/1","summary":"approval","source":"FDA"},
                             {"title":"Company hires CEO","url":"http://f/2","summary":"","source":"Fierce"}]
te._ask_json=lambda p, thinking_budget=0: {"index":0,"title_ko":"신약 X 승인","keywords_ko":"신약 X","keyword_en":"new drug","keyword_label_ko":"신약","condition_en":"approval","why":"승인"}
# 2026-11-08: 공식 자료(임상 등록·논문 수)가 없으면 뉴스·기사 발췌만으로는 쓰지 않음
_ct, _ax = te.clinical_trials_block, te.papers_block
te.clinical_trials_block = lambda *a: ""
te.papers_block = lambda *a: ""
assert te.discover_bio() == [] and te.discover_tech() == []
te.clinical_trials_block = lambda *a: "[공식 자료 - 임상]\n- 등록된 임상시험 전체: 10건\n"
te.papers_block = lambda *a: "[공식 자료 - 논문]\n- 논문 10편\n"
b=te.discover_bio(); assert b[0]["score"]==2.0 and b[0]["topic_key"].startswith("bio:") and "[공식 자료 - 임상]" in b[0]["facts_text"], b
_aj2 = te._ask_json
te._ask_json = lambda p, thinking_budget=0: {"index":0,"title_ko":"x","keywords_ko":"x","condition_en":"eye disease","why":"x"}
assert te.discover_bio() == []           # 기사에 없는 넓은 질환명이면 쓰지 않음(11-08)
te._ask_json = _aj2
t=te.discover_tech(); assert t and t[0]["category"]=="tech" and "[공식 자료 - 논문]" in t[0]["facts_text"]
_aj = te._ask_json
te._ask_json = lambda p, thinking_budget=0: {"index":0,"title_ko":"x","keywords_ko":"x","keyword_en":"lunar drug","why":"x"}
assert te.discover_tech() == []          # 기사에 없는 검색어(달 착륙)면 자료가 안 맞으니 쓰지 않음(11-08)
te._ask_json = _aj
# 11-12: 광고 기사(Sponsored … Provided by 회사)는 빼고 다시 고름, 둘 다 광고면 쓰지 않음
assert te.is_sponsored("Sponsored Rethinking metals. Provided by Outokumpu The") and not te.is_sponsored("The probe, sponsored by NASA, flew")
_sc = te.scrape_text
te.scrape_text = lambda u, limit=3000: ("Sponsored text. Provided by Acme " if u.endswith("/1") else "new drug 본문 ") * 30
t = te.discover_tech(); assert t and "http://f/2" in t[0]["facts_text"] and "Acme" not in t[0]["facts_text"], t
te.scrape_text = lambda u, limit=3000: "Sponsored text. Provided by Acme new drug " * 30
assert te.discover_tech() == []
te.scrape_text = _sc
# 11-12: 투자 유치·펀드 소식은 기술 소식이 있으면 뺌(없으면 그대로)
_ff = te.fetch_feed
te.fetch_feed = lambda url, d=3: [{"title": "Proximal Ventures raises debut fund", "url": "http://f/9", "summary": "new drug", "source": "TC"},
                                  {"title": "New drug robot arm", "url": "http://f/8", "summary": "new drug", "source": "IEEE"}]
t = te.discover_tech(); assert t and "http://f/8" in t[0]["facts_text"] and "f/9" not in t[0]["facts_text"], t
assert te._MONEY_NEWS.search("Startup raises $20M Series A") and not te._MONEY_NEWS.search("Fundamental physics of batteries")
# 11-18: 이미 쓴 기사(반복 금지 기간 안)는 고르기 전에 뺌 → 다음 기사가 골라짐
_rk = te._recent_keys
te._recent_keys = lambda code: {"tech:" + te._slug("New drug robot arm")}
te.fetch_feed = lambda url, d=3: [{"title": "New drug robot arm", "url": "http://f/8", "summary": "new drug", "source": "IEEE"},
                                  {"title": "Another new drug chip", "url": "http://f/7", "summary": "new drug", "source": "IEEE"}]
t = te.discover_tech(); assert t and "http://f/7" in t[0]["facts_text"] and "http://f/8" not in t[0]["facts_text"], t
te._recent_keys = _rk
te.fetch_feed = _ff
# 자료 블록 계산이 맞는지(인터넷 대신 가짜 건수)
te.clinical_trials_block, te.papers_block = _ct, _ax
def fake_ct(**p):
    adv = p.get("filter.advanced", "")
    if "PHASE3" in adv: return 50
    if "StartDate" in adv: return 100 + (int(adv.split("[")[2][:4]) - 2000)
    if p.get("filter.overallStatus"): return 25
    if p.get("query.intr"):
        assert p.get("query.cond"), p      # 11-18: 약 임상 수는 그 질환 안에서만 셈
        return 7
    return 200
te._ct_count = fake_ct
blk = te.clinical_trials_block("obesity", "semaglutide", "비만", "세마글루타이드")
assert "질환 '비만'" in blk and "'세마글루타이드')" in blk and "obesity" not in blk, blk
# 11-11: 특정 약이 있으면 그 약 임상 수 + 질환 전체 건수만(곁가지 통계로 분량 채우기 방지)
assert "등록된 임상시험 전체: 200건" in blk and "이 들어간 임상: 7건(이 질환 전체의 3.5%, 코드 계산)" in blk and "모집 중" not in blk and "해마다" not in blk and "읽는 법" in blk, blk
blk2 = te.clinical_trials_block("obesity", "", "비만")
assert "모집 중인 임상: 25건(전체의 12.5%, 코드 계산)" in blk2 and "3상(허가 신청 직전 단계) 임상: 50건(전체의 25.0%" in blk2, blk2
assert "코드 요약" in blk2.split("해마다 새로 시작한 임상 수")[1] and "가장 많던 해" in blk2, blk2
te._ct_count = lambda **p: None
assert te.clinical_trials_block("obesity") == "" and te.clinical_trials_block("") == ""
import datetime as _dt
_y = _dt.datetime.now().year
def fake_oa(params):
    if params.get("group_by"):
        return {"group_by": [{"key": str(yy), "count": 100 + 25 * (yy - (_y - 5))} for yy in range(_y - 6, _y + 1)]}
    return {"meta": {"count": 60 if f"from_publication_date:{_y}-" in params["filter"] else 40}}
te._openalex = fake_oa
ab = te.papers_block("solid-state battery", "고체 배터리")
assert "주제 '고체 배터리'" in ab and "solid-state" not in ab, ab
assert "해마다 나온 논문 수" in ab and "(+100.0%)" in ab and "+50.0%(코드 계산)" in ab, ab
# 11-09: 연도별 나열 대신 요약(처음·마지막·가장 많던/적던 해) - 작가가 해마다 숫자를 줄글로 옮기지 않게
assert "코드 요약" in ab and "나열하지" not in ab and "가장 많던 해" in ab and f"{_y - 3}년 125편" not in ab, ab
te._openalex = lambda p: None
assert te.papers_block("x") == "" and te.papers_block("") == ""
tb = te.trend_interest_block("단풍", {"series": [10.0] * 76 + [50.0] * 14})
assert "최고점의 100%" in tb and "+400%" in tb and "배(코드 계산)" in tb, tb
assert te.trend_interest_block("단풍", {"series": [1.0] * 5}) == "" and te.trend_interest_block("x", None) == ""
te._ask_json=lambda *a, **k: {"index":-1}
assert te.discover_bio()==[] and te.discover_tech()==[] and te.discover_society()==[]
te._ask_json=lambda *a, **k: {"index":2,"title_ko":"출생아 수","keywords_ko":"출생아 수","why":"발표"}
assert te.discover_society()==[]          # 공식 통계 표가 없으면 뉴스 제목만으로는 쓰지 않음(2026-11-08)
# 11-18: 표는 뉴스 제목으로만 고름 - '초등 입학생 30만 명 붕괴'에 출생아 표를 붙이지 않음
assert te._kosis_table_for("초등 입학생 첫 30만 명 붕괴…학교 연쇄 파장") is None
assert te._kosis_table_for("올해 출생아 수 반등")["key"] == "vital"
te._kosis_table_for=lambda q: {"name":"출생"}
te.kosis_fact_block=lambda tb: ("[공식 통계 - KOSIS]\n- 출생아 수: 2025년 1명", {"series":[]})
te._kosis_chart=lambda tb, sm: None
s=te.discover_society(); assert s and s[0]["score"]==1.1 and s[0]["facts_text"].startswith("[공식 통계"), s
assert "뉴스" in s[0]["topic_key"], s[0]["topic_key"]     # 11-18: 주제 이름은 AI 검색어('출생아 수')가 아니라 뉴스 제목으로
# energy
import yfinance as yf
class T:
    def __init__(s,t): s.t=t
    def history(s, period):
        n=250; base=[100.0]*n
        if s.t=="KC=F": base=[100.0]*(n-22)+[100+i for i in range(22)]   # +21% month
        return pd.DataFrame({"Close":base})
yf.Ticker=T
e=te.discover_energy(); assert e and e[0]["topic_key"]=="energy:KC=F", e
print(e[0]["title_seed"], e[0]["score"])
# 11-18: 최근 21일 안에 쓴 종목(KC=F)은 빼고 고름 → 움직임이 약한 나머지만 남아 쉼(같은 주제 반복 대신)
_rk2 = te._recent_keys
te._recent_keys = lambda code: {"energy:KC=F"}
assert te.discover_energy() == []
te._recent_keys = _rk2
yf.Ticker=lambda t: type("X",(),{"history":lambda s,period: pd.DataFrame({"Close":[100.0]*250})})()
assert te.discover_energy()==[]
# trend
import trend_engine
trend_engine.get_trending_searches=lambda geo: ["단풍 명소","홍길동","공기 튀김기"]
trend_engine.get_interest=lambda kws, geo, timeframe: {kws[0]:{"momentum_pct":50.0,"latest":80,"series":[10.0]*60+[80.0]*30}}
te._ask_json=lambda *a, **k: {"picks":[{"keyword":"단풍 명소","why":"계절"},{"keyword":"없는말","why":""}]}
te._trend_bodies=lambda kw: [("연합뉴스", "본문 "*100), ("KBS", "본문 "*100)]   # 12-02 기사 본문 2개 필요
tr=te.discover_trend(); assert len(tr)==1 and tr[0]["score"]==1.5 and "검색 관심도 - 구글 트렌드" in tr[0]["facts_text"], tr
trend_engine.get_interest=lambda kws, geo, timeframe: {}
assert te.discover_trend()==[]           # 관심도 자료가 없으면 쓰지 않음
cb=te.closing_block("출처", te.google_news("x",2))
assert "<b>" not in cb and "&lt;b&gt;" in cb
# 2026-11-08: 독자가 실제로 검색하는 말(구글·네이버 자동완성)을 FAQ 자료로 - 사실 자료가 아니라는 표시, 너무 적으면 안 붙임
te._suggest_google = lambda q: [q, q + " 뜻", "레버리지 ETF 장기투자 손실", "레버리지 ETF 추천 종목 순위 2026 최신 정리 모음 총정리 보기"]
te._suggest_naver = lambda q: ["레버리지 ETF 세금", "레버리지 etf 세금", "레버리지 etf 디시", "레버리지 etf 추천"]
qb = te.search_questions_block("레버리지 ETF")
assert qb.startswith("[독자가 실제로 검색하는 말") and "사실 자료가 아님" in qb and "- 레버리지 ETF 장기투자 손실" in qb, qb
assert qb.lower().count("- 레버리지 etf 세금\n") == 1 and "총정리 보기" not in qb and "디시" not in qb and "추천" not in qb.split("]")[1] and "\n- 레버리지 ETF\n" not in qb, qb
te._suggest_google = lambda q: []
te._suggest_naver = lambda q: []
assert te.search_questions_block("레버리지 ETF") == "" and te.search_questions_block("") == ""
te._suggest_google = lambda q: ["레버리지 ETF 세금", "레버리지 ETF 환전 시점", "레버리지 ETF 변동성", "레버리지 ETF 원리"]
te._suggest_naver = lambda q: []
qf = te.search_questions_block("레버리지 ETF", facts="QQQ 변동성 21% 세금 22% 원리")
assert "환전 시점" not in qf and "- 레버리지 ETF 변동성" in qf, qf     # 자료에 근거 낱말이 없는 검색어는 뺌
print("search questions ok")
# 11-12: 인구사회는 외국 소식을 계기·관련 뉴스에서 뺌('한국 … 세계 최저'는 남김)
assert [n["title"] for n in te._domestic([{"title": "브라질 1인가구 1560만…[글로벌 1인가구]"}, {"title": "한국 출산율 세계 최저"}, {"title": "1인 가구 36% 돌파"}])] == ["한국 출산율 세계 최저", "1인 가구 36% 돌파"]
# 11-18: 영어 원문 금액 뒤에 한국식 읽기를 붙임($0.4 billion을 '0.4억'으로 잘못 옮기는 실수 막기)
assert te.ko_amounts("from $0.4 billion to $2.22 billion, raised $27.5 million") == "from $0.4 billion(약 4억) to $2.22 billion(약 22억 2,000만), raised $27.5 million(약 2,750만)", te.ko_amounts("from $0.4 billion to $2.22 billion, raised $27.5 million")
print("adapters ok")
