"""
ETF 외 분야(트렌드 / 신기술·특허 / 바이오·신약 / 에너지·자원·기후 / 인구·사회) 공용 엔진.

하루 두 번째 글(ETF 1 + 다른 분야 1)을 담당한다. 분야를 순서대로 돌리지 않고, 그날
실제로 소식이 있는 분야를 고른다(소식 강도 + 오래 안 쓴 분야 가산점 + 약간의 무작위).
마땅한 소식이 없으면 그날은 건너뛴다.

흐름:
  --discover : 분야별 발굴기 → 분야 고르기 → 텔레그램 추천(승인 버튼). pending_topic.json 저장
  (승인 확인은 etf_auto.run_check_approval이 ETF 추천과 함께 처리 → APPROVED_TOPIC:<분야>)
  --run      : 승인된 후보로 글쓰기 → 품질 검사 → 발행 또는 임시글 (BLOG_CATEGORY=<분야>로 실행)

글쓰기 핵심부(produce_article)는 ETF 기초 가이드/이슈 해설(explainer_engine.py)도 같이 쓴다.
실제 글쓰기는 편집국 ondo/writing/desk.py(기획 → 한 번에 쓰기 → 교열 → 편집장 검토 → 고쳐쓰기)가 한다.
"""
import argparse
import html
import json
import os
from ondo.media import sources as _sources  # 2026-11-11 '직접 확인하는 곳' 링크
import random
import re
import time
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime

import requests

from blog_engine import (
    get_gemini_response, _post_process_blog_content, _inject_table_of_contents,
    _check_duplicate, _load_state, _register_article, publish_to_wordpress,
    _telegram_send_message, _load_json_file, _save_json_file, get_wordpress_recent_posts,
    wp_find_post_by_url, wp_update_post,
    _insert_operator_memo, _discover_due, _mark_discovered,
)
import media_engine
from ondo.checks.editlog import EditLog
from ondo.checks.lint import text_of as lint_text
from ondo.writing.desk import write_article

PENDING_TOPIC_FILE = "pending_topic.json"
CONFIRMED_TOPIC_FILE = "confirmed_topic2_context.json"
REMINDER_MAX_DAYS = 3
MIN_PICK_SCORE = 1.0          # 소식 강도+가산점 합이 이보다 낮으면 그날은 건너뜀
STALENESS_FULL_DAYS = 14      # 이 일수만큼 비면 가산점 최대
STALENESS_MAX_BONUS = 0.8

CATEGORIES = {
    "trend": {"label": "트렌드", "kind": "트렌드 해설", "repeat_days": 60, "rules": (
        "- [트렌드 원칙] 사람들이 왜 이것에 관심을 갖는지(배경, 계기, 숫자)를 중심으로 쓰세요. 특정 개인의 "
        "사생활·사건사고·정치적 주장은 다루지 마세요.\n"
        "- 마지막에 이 흐름과 연결되는 산업이나 생활 변화를 한두 문장으로 짚되, 특정 종목 매수 권유는 하지 마세요.\n")},
    "tech": {"label": "신기술·특허", "kind": "신기술 해설", "repeat_days": 45, "rules": (
        "- [기술 원칙] 기술이 무엇이고 무엇이 새로운지, 아직 확인되지 않은 것은 무엇인지 구분해 쓰세요. "
        "회사 발표를 사실처럼 단정하지 말고 '발표에 따르면'으로 출처를 밝히세요.\n"
        "- 특허를 언급할 때는 자료에 있는 출원인·번호·내용만 쓰세요.\n"
        # 11-18 사람 읽기(광학 컴퓨팅 12/20): '도파관·푸리에 변환·공동 광학 패키징'이 풀이 없이 남음. 작가가 기억으로 풀면 검토가
        # '자료에 없는 설명'으로 막으므로(11-03 경험) 풀이를 지어내지 말고, 원문이 설명한 '하는 일'로 바꾸거나 빼게 한다.
        "- 원문의 전문 기술 용어는 자료에 뜻이 나와 있을 때만 쓰고 그 뜻을 바로 붙이세요. 자료에 뜻이 없으면 용어 대신 원문이 설명한 "
        "그 기술이 하는 일로 쓰거나(예: '데이터가 지나가는 길에서 바로 계산하는 부품') 빼세요. 용어 뜻을 기억으로 지어내지 마세요.\n")},
    "bio": {"label": "바이오·신약", "kind": "바이오 소식 해설", "repeat_days": 45, "rules": (
        "- [의학 정보 원칙] 승인·임상 결과처럼 자료에 있는 사실만 쓰세요. '완치', '부작용 없음' 같은 단정, "
        "복용·치료 권유, 개인 의료 조언은 절대 금지합니다. 임상 단계(1·2·3상)와 승인 여부를 정확히 구분하세요.\n"
        # 11-08 시험: 이 안내를 본문에 넣으라고 했더니 검토가 '의료 권유'(치명)·'어느 글에나 들어갈 일반론'(중요)으로 매번 막음.
        # 글 끝 안내문(closing_block)에 시스템이 이미 넣는다 → 본문에는 쓰지 않게 바꿈.
        "- '치료 결정은 의료진과 상의하세요' 같은 안내는 글 끝에 시스템이 넣으니 본문에 쓰지 마세요.\n"
        "- 원문이 영어여도 의학 용어는 한국어로만 쓰세요(예: keratitis → 각막염, placebo → 위약). 영어 단어를 본문에 남기지 마세요.\n"
        # 11-08 사람 눈 읽기: '확인 기준'을 임상 등록 비율(3상 14.8%)로 내세워 뜻이 안 통함 - 그 숫자는 배경일 뿐
        "- 본문에서 판단 기준으로 쓸 숫자는 이 소식의 숫자로 쓰세요(임상 단계, 1차 평가지표 충족 여부, 위약 대비 부작용 비율, 남은 일정). "
        "임상 등록 건수·비율은 '이 질환 연구가 얼마나 활발한지' 배경 설명으로만 쓰고 개별 약을 판단하는 기준으로 쓰지 마세요.\n")},
    "energy": {"label": "에너지·자원·기후", "kind": "에너지·자원 해설", "repeat_days": 21, "rules": (
        "- [자원 원칙] 가격 변화는 사실 자료의 숫자로만 쓰고, 원인은 뉴스에 나온 설명을 출처와 함께 소개하세요. "
        "앞으로의 가격을 단정해서 예측하지 마세요.\n")},
    "society": {"label": "인구·사회", "kind": "통계로 보는 사회", "repeat_days": 30, "rules": (
        "- [사회 원칙] 통계 숫자와 발표 기관을 정확히 쓰세요. 특정 정당·정책에 대한 찬반 의견은 쓰지 마세요.\n")},
}

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"}


# ============================================================
# 공용 도우미
# ============================================================


def _recent_rewrite(topic_id, days=14, root=None):
    """12-09: 같은 글을 통째로 다시 쓰는 실행이 14일 안에 이미 있었는지(logs/ 기록). VOO 13번·환율 11번·중국 8번을 다시 써도
    점수는 0.85~0.88에서 맴돌았다 → 두 번째부터는 막고, 남은 지적은 최고 판 임시글을 문장 단위로 고친다(FORCE_REWRITE=1이면 통과)."""
    import datetime, glob, json
    root = root or os.path.dirname(os.path.abspath(__file__))
    since = (datetime.datetime.utcnow() - datetime.timedelta(days=days)).strftime("%Y-%m-%d")
    for f in sorted(glob.glob(os.path.join(root, "logs", "*", "*.json")), reverse=True):
        try:
            d = json.load(open(f, encoding="utf-8"))
        except Exception:
            continue
        if str(d.get("started_at", ""))[:10] < since or d.get("topic_id") != topic_id:
            continue
        r = d.get("result") or {}
        if str(r.get("reason", "")).startswith("다시 쓴") or any(
                st.get("step") in ("다시 쓰기", "최고 판 임시글") for st in d.get("steps") or []):
            return str(d.get("started_at", ""))[:10]
    return None


def _keep_best_draft(post_id, title, body, tags, log):
    """12-09 사용자 '지적이 나면 통으로 고치지 말고 네가 고치면 되잖아': 미달 판도 버리지 않고 가장 높은 판을 임시글로 남김
    → 회장·지부가 남은 지적만 문장 단위로 고침(patch) → 좋은 모델 사실 검증 → 공개. 다시 쓰기 반복(884 6번·881 4번)이
    판마다 새 오류를 만들어 점수가 오르내리던 문제. 원래 글이 임시글이면 그 자리에, 공개 글이면 새 임시글로(공개 글은 안 건드림)."""
    import requests
    import blog_engine as be
    h = {"Authorization": f"Bearer {be.WP_OAUTH_TOKEN}"}
    base = f"https://public-api.wordpress.com/rest/v1.1/sites/{be.WP_SITE_ID}/posts"
    try:
        st = requests.get(f"{base}/{post_id}", headers=h, params={"fields": "status"}, timeout=20).json().get("status")
        if st == "draft":
            ok = wp_update_post(post_id, title=title, content=body, tags=tags, status="draft")
            keep = post_id if ok else None
        else:
            r = requests.post(f"{base}/new/", headers=h, timeout=60,
                              data={"title": title, "content": body, "status": "draft", "tags": ",".join(tags or [])})
            keep = r.json().get("ID") if r.ok else None
        log.step("최고 판 임시글", post_id=keep, of=post_id, original_status=st)
        print(f"📝 최고 판 임시글: {keep} (원래 글 {post_id}, {st}) - 남은 지적은 patch로 고친 뒤 사실 검증")
        return keep
    except Exception as e:
        print(f"⚠️ 최고 판 임시글 저장 실패: {type(e).__name__}: {e}")
        return None


def _retire_old_fixes(post_id):
    """11-24: 같은 자리에 다시 쓰면 옛 본문용 고침(lab/patches)·다시 검증(lab/recheck)은 맞지 않음 →
    이름을 바꿔 치움(지우지 않음). 안 치우면 새 글 공개 판정이 옛 고침을 찾다가 막힘(809 등 보류 9편 다시 쓰기)."""
    import datetime
    root = os.path.dirname(os.path.abspath(__file__))
    tag = datetime.datetime.utcnow().strftime("%Y%m%d%H%M")
    for sub in ("patches", "recheck"):
        f = os.path.join(root, "lab", sub, f"{post_id}.json")
        if os.path.exists(f):
            os.replace(f, os.path.join(root, "lab", sub, f"{post_id}.before-rewrite-{tag}.json"))
            print(f"ℹ️ 다시 쓰기: 옛 {sub}/{post_id}.json → before-rewrite-{tag}")
    mark = os.path.join(root, "lab", "patches", f"{post_id}.before-rewrite-{tag}.json")
    if not os.path.exists(mark):     # 12-08: 옛 고침이 없어도 다시 쓴 시각을 남김(옛 실행 기록으로 검증 막기 - publish_passed)
        os.makedirs(os.path.dirname(mark), exist_ok=True)
        open(mark, "w", encoding="utf-8").write("[]")

def google_news(query, max_results=5):
    """구글 뉴스 RSS 검색(한국어). 링크는 구글 뉴스 주소라 본문 수집은 안 되고 제목·매체만 쓴다."""
    url = f"https://news.google.com/rss/search?q={urllib.parse.quote_plus(query)}&hl=ko&gl=KR&ceid=KR:ko"
    # 11-12: 10:13Z 실행에서 5번 모두 HTTPError(상태 코드 모름) → 인구사회 후보 0, 다음 실행엔 정상(일시 막힘).
    # 상태 코드를 남기고, 일시 막힘(429·5xx·연결 오류)이면 잠깐 쉬고 한 번 더 시도한다.
    for attempt in (1, 2):
        try:
            r = requests.get(url, headers=UA, timeout=12)
            r.raise_for_status()
            root = ET.fromstring(r.content)
            return [{"title": i.findtext("title", "").strip(), "url": i.findtext("link", "").strip(),
                     "source": i.findtext("source", "Google News").strip(), "date": i.findtext("pubDate", "").strip()}
                    for i in root.findall(".//item")[:max_results]]
        except Exception as e:
            code = getattr(getattr(e, "response", None), "status_code", None)
            retry = attempt == 1 and (code is None or code == 429 or code >= 500) and not isinstance(e, ET.ParseError)
            print(f"ℹ️ 뉴스 검색 실패({query}): {type(e).__name__}{f' {code}' if code else ''}{' - 다시 시도' if retry else ''}")
            if not retry:
                return []
            time.sleep(3)
    return []


def fetch_feed(url, max_age_days=3):
    """RSS를 읽어 최근 글 목록을 돌려준다 [{title, url, summary, source}]."""
    import feedparser
    out = []
    try:
        feed = feedparser.parse(requests.get(url, headers=UA, timeout=15).content)
        cutoff = time.time() - max_age_days * 86400
        source = (feed.feed.get("title") or urllib.parse.urlparse(url).netloc).strip()
        for e in feed.entries:
            ts = e.get("published_parsed") or e.get("updated_parsed")
            if ts and time.mktime(ts) < cutoff:
                continue
            summary = re.sub(r"<[^>]+>", " ", e.get("summary", "") or "")
            # 제목에 링크 태그가 섞여 오는 RSS가 있다(2026-11-08 Fierce Biotech: 주제 이름이 'a-href-https-…'가 됨)
            title = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", e.get("title", "") or ""))).strip()
            if is_sponsored(title) or is_sponsored(summary.strip()):
                continue               # 광고 기사(아래 is_sponsored) - 모든 분야 RSS에 공통
            out.append({"title": title, "url": e.get("link", ""), "summary": re.sub(r"\s+", " ", summary)[:600],
                        "source": source})
    except Exception as e:
        print(f"ℹ️ RSS 읽기 실패({url}): {type(e).__name__}")
    return out


# 광고 기사(업체가 돈 내고 실은 글)는 독립 보도가 아니라 쓰지 않는다(11-12 시험: MIT Tech Review 'Sponsored … Provided by Outokumpu'
# 기사로 글을 써서 회사 홍보 문구가 자료가 됨, 가치 0.6). 기사 앞부분에 붙는 표시만 본다(본문 속 'sponsored by' 언급은 무시).
def is_sponsored(text):
    head = (text or "")[:300]
    return bool(re.search(r"^\W*(sponsored|partner content|paid content|advertorial|promoted)\b", head, re.I)
                or re.search(r"\b(?:Provided by|In partnership with|Brought to you by)\s+[A-Z]", head))


def scrape_text(url, limit=3000):
    try:
        from bs4 import BeautifulSoup
        r = requests.get(url, headers=UA, timeout=12)
        r.raise_for_status()
        text = " ".join(p.get_text(" ", strip=True) for p in BeautifulSoup(r.text, "html.parser").find_all("p"))
        return text[:limit] if len(text) > 200 else ""
    except Exception:
        return ""


def _ask_json(prompt, thinking_budget=0):
    try:
        res = get_gemini_response(prompt, thinking_budget=thinking_budget)
        return json.loads(re.sub(r"```[a-zA-Z]*\n?|```", "", res or "").strip())
    except Exception as e:
        print(f"ℹ️ AI 판단 실패: {type(e).__name__}")
        return None


def _news_block(items):
    return "\n".join(f"- {n['title']} ({n['source']}) {n['url']}" for n in items) or "- 수집된 뉴스 없음"


def _slug(text):
    return re.sub(r"[^0-9a-z가-힣]+", "-", str(text).lower()).strip("-")[:60]


# ============================================================
# 글쓰기 핵심부 (ETF 가이드/이슈도 사용)
# ============================================================

def _assemble(html_text):
    """완성 HTML → (제목, 본문, 태그). 제목은 워드프레스 제목 칸으로, 태그 줄은 태그 칸으로 옮긴다."""
    body = re.sub(r"```[a-zA-Z]*\n?|```", "", html_text or "").strip()
    tags = []
    m = re.search(r"태그:\s*([^\n<]+)", body)
    if m:
        tags = [re.sub(r"[#,.]", "", t).strip() for t in m.group(1).split() if t.strip()][:5]
        body = body[:m.start()] + body[m.end():]
        body = re.sub(r"<p>\s*</p>", "", body)
    title_m = re.search(r"<h1[^>]*>(.*?)</h1>", body, flags=re.S)
    title = re.sub(r"<[^>]+>", "", title_m.group(1)).strip() if title_m else ""
    body = re.sub(r"<h1[^>]*>.*?</h1>", "", body, count=1, flags=re.S)
    body = re.sub(r"(<h[2-4][^>]*>\s*(?:🔸\s*)?)part\s*\d+\s*[:.\-)]?\s*", r"\1", body, flags=re.I)
    body = _inject_table_of_contents(_post_process_blog_content(body, rewrite_words=False))
    return title, body, tags


_NEWS_LI = re.compile(r'<li><a href="[^"]*" target="_blank" rel="noopener">([^<]*)</a> - ([^<]*)</li>')


def cited_news_only(closing, body):
    """12-16: 글 끝 출처 상자의 뉴스 줄은 본문이 그 매체·기사 제목을 말할 때만 남긴다
    (1460·1499·1247·1530 네 번 - 안 쓴 기사 6건이 출처로 붙어 재검증·회장 patch로 지움). 자료 출처 줄·'직접 확인' 링크는 그대로."""
    import html as _h
    plain = re.sub(r"<[^>]+>", " ", body or "")
    def keep(m):
        src, title = _h.unescape(m.group(1)).strip(), _h.unescape(m.group(2)).strip()
        return m.group(0) if (src and src in plain) or (title and title[:15] in plain) else ""
    out = _NEWS_LI.sub(keep, closing or "")
    return re.sub(r'<ul style="[^"]*"></ul>', "", out)


def closing_block(source_note, news, extra_note=""):
    esc = html.escape
    items = "".join(f'<li><a href="{esc(n["url"])}" target="_blank" rel="noopener">{esc(n["source"])}</a> - {esc(n["title"])}</li>'
                    for n in news if n.get("url"))
    return (
        '<div style="margin-top:30px;padding:16px;background:#f8f9fa;border-radius:6px;font-size:13px;line-height:1.7;">'
        f"<strong>📌 자료 출처</strong><br/>{source_note}"
        + (f'<ul style="margin:8px 0 0 18px;">{items}</ul>' if items else "") + "</div>"
        '<p style="margin-top:20px;font-size:12px;color:#5c6575;line-height:1.7;">'
        "이 글은 공개 자료를 정리한 정보 제공용 글이며, 특정 상품의 매수·매도나 의료적 판단을 권유하지 않습니다."
        f"{extra_note}</p>"
    )


def _add_media(body, title, category_label, chart, visual_html=""):
    """본문에 시각 자료 최대 1개 + 사진 최대 1장. 실패하면 그냥 넘어간다(글은 그대로 발행).
    시각 자료는 움직이는 그래프(ondo/media/charts.py) - 그림 업로드가 필요 없다(2026-10-31 사용자 선택).
    visual_html이 있으면(세금 계산표·온도계 등 코드가 만든 것) 그것을, 없으면 chart 자료로 그래프를 그린다."""
    from ondo.media import charts
    photo_block = ""
    chart_block = visual_html or (charts.plotly_html(chart) if chart else "")
    # ETF 글은 자체 차트가 있고 돈·주식 사진은 의미가 없어 사진을 넣지 않는다.
    if os.environ.get("UNSPLASH_ACCESS_KEY") and not str(category_label).startswith("ETF"):
        q = _ask_json(
            f"블로그 글 제목: {title}\n이 글 도입부에 넣을 사진을 Unsplash에서 찾으려 합니다. 글 내용을 상징하는 "
            "사물·풍경 위주의 영어 검색어(2~4단어)를 정하세요. 특정 인물·브랜드 로고·의료 시술 장면은 피하세요.\n"
            'JSON으로만: {"query_en": "영어 검색어", "alt_ko": "사진 설명 한 문장(한국어)"}') or {}
        photo = media_engine.unsplash_photo(q.get("query_en", ""))
        photo_block = media_engine.photo_html(photo, q.get("alt_ko", ""))
    # 본문 그림 자리(최대 2개)도 함께 정한다 - 사용자가 ComfyUI로 그림을 보내면 그 자리가 채워진다.
    return media_engine.plan_layout(body, photo_block, chart_block, n_slots=media_engine.MAX_BODY_IMAGES)


def _recent_visuals():
    from ondo.writing.analysis import recent_visual_combos
    return recent_visual_combos(_load_state())


def _link_candidates(title_seed):
    """'함께 보면 좋은 글' 후보. 이 글 자신(다시 쓰기 대상, 제목이 거의 같은 글)은 뺀다.
    2026-10-31: 다시 쓴 글이 바뀌기 전 자기 자신을 추천했다."""
    from ondo.checks.lint import _grams
    replace_url = os.environ.get("REPLACE_URL", "").strip().rstrip("/")
    seed = _grams(title_seed)
    _m = re.search(r"[?&]p=(\d+)", replace_url)
    _rid = _m.group(1) if _m else ""
    out = []
    # 7월 QQQ 시험 글(품질 문제로 사용자가 지울 예정)은 추천하지 않는다 - 지우면 끊긴 링크가 됨(2026-11-05)
    min_date = os.environ.get("LINK_MIN_DATE", "2026-10-01")
    for p in get_wordpress_recent_posts() or []:
        if replace_url and str(p.get("link", "")).rstrip("/") == replace_url:
            continue
        if _rid and str(p.get("id")) == _rid:      # 12-08 854: ?p=번호로 주면 예쁜 주소와 글자가 달라 자기 글을 추천(2번째)
            continue
        if p.get("date") and p["date"] < min_date:
            continue
        g = _grams(p.get("title", ""))
        if seed and g and len(seed & g) / len(seed | g) >= 0.35:
            continue
        out.append(p)
    return out


def produce_article(*, kind_label, title_seed, facts_text, rules, category_label, article_type, topic_id,
                    memo="", closing_html="", meta=None, chart=None, visual_html="",
                    drawer=None, drawer_html=None, top_html="", extra_data=None, must_answer=None, search_seed="", lead=None):
    """
    if os.environ.get("REPLACE_URL", "").strip() and os.environ.get("FORCE_REWRITE") != "1":
        prev = _recent_rewrite(topic_id)
        if prev:
            msg = (f"⛔ 다시 쓰기 멈춤: '{topic_id}'는 {prev}에 이미 통째로 다시 썼어요(14일 안). "
                   "남은 지적은 최고 판 임시글을 문장 단위로 고치세요(patch → fact-recheck). 꼭 필요하면 FORCE_REWRITE=1")
            print(msg)
            _telegram_send_message(msg)
            return "failed", title_seed, ""
편집국(ondo/writing/desk.py)에서 글 쓰기 → 조립 → 중복 검사 → 발행/임시글 → 기록 → 텔레그램.
    단계마다 무슨 일이 있었는지는 편집 기록부(logs/)에 남는다.
    drawer/drawer_html: 시각 자료 서랍(ETF 종목 분석) - 기획이 고른 것만 정해진 섹션 뒤에 넣는다.
    top_html: 글 맨 위 띠(온도 서명). extra_data: 기록부에 같이 남길 자료(종목 분석의 시리즈 추적용 숫자).
    반환: (상태 "publish"/"draft"/"failed", 제목, 주소)"""
    print(f"📋 [{kind_label}] {title_seed} - 편집국 시작")
    if search_seed and "[독자가 실제로 검색하는 말" not in facts_text:
        facts_text = facts_text + "\n" + search_questions_block(search_seed, facts=facts_text)
    if os.environ.get("FACTS_ONLY"):      # 12-02 dry:주제 - 작가가 받을 자료만 출력하고 멈춤(기록부·Gemini 없음)
        print(f"===== 자료만 보기: {kind_label} · {topic_id} · {title_seed} =====")
        if lead:
            print(f"[첫 섹션 질문] {lead.get('q', lead) if isinstance(lead, dict) else lead}")
        print(facts_text)
        print(f"[자료 글자 수] {len(facts_text):,} / 시스템 표 {visual_html.count('<table')}개 / 필수 질문 {len(must_answer or [])}개")
        return "dry", title_seed, ""
    log = EditLog(article_type, topic_id, title_seed, category=os.environ.get("BLOG_CATEGORY", ""))
    try:
        result = write_article(kind_label=kind_label, title_seed=title_seed, facts_text=facts_text, rules=rules,
                               category_label=category_label, log=log, memo=memo,
                               recent_posts=_link_candidates(title_seed), drawer=drawer,
                               avoid_visuals=_recent_visuals() if drawer else (), must_answer=must_answer, lead=lead,
                               visual_texts=[lint_text(visual_html)] if visual_html else [])
    except Exception as e:      # 글쓰기 도중 예상 못 한 오류도 기록부와 텔레그램에 이유를 남긴다
        log.data["result"]["reason"] = f"글쓰기 중 오류: {type(e).__name__}: {str(e)[:200]}"
        result = None
    if not result:
        reason = log.data["result"].get("reason", "알 수 없음")
        log.finish(status="failed")
        _telegram_send_message(f"⚠️ [{kind_label}] '{title_seed}' 글쓰기 실패\n이유: {reason}\n{log.summary_line()}\n"
                               f"자세한 기록: {log.path}")
        return "failed", title_seed, ""
    plan = result["plan"]
    title, body, tags = _assemble(result["html"])
    # 11-20 회사 태그(기업 소개 글 ↔ 제품·기술 글을 잇는 고리) - 작가가 고른 태그보다 앞에 둔다
    for _t in reversed((meta or {}).get("tags") or []):
        if _t not in tags:
            tags.insert(0, _t)
    title = title or plan.get("title") or title_seed
    picks = plan.get("visuals") or []
    if picks and drawer_html:
        from ondo.writing.analysis import insert_visuals
        body = insert_visuals(body, picks, drawer_html)
    if top_html:
        body = top_html + body
    if memo:
        body = _insert_operator_memo(body, memo)
    body, slots = _add_media(body, title, category_label, chart, visual_html)
    body += cited_news_only(closing_html, body)

    # 다시 쓰기: REPLACE_URL이 있으면 새 글 대신 그 글을 바꾼다(중복 검사 건너뜀 - 자기 자신과 비슷한 게 당연)
    replace_url = os.environ.get("REPLACE_URL", "").strip()
    target = wp_find_post_by_url(replace_url) if replace_url else None
    if replace_url and not target:
        log.finish(status="failed", reason=f"바꿀 글을 못 찾음: {replace_url}", title=title)
        _telegram_send_message(f"⚠️ 다시 쓰기 실패: 바꿀 글을 못 찾았어요\n{replace_url}")
        return "failed", title, ""
    if not target and _check_duplicate(title, body, _load_state()):
        log.finish(status="failed", reason="이미 올린 글과 너무 비슷함", title=title)
        _telegram_send_message(f"⚠️ 발행 중단: '{title}'이(가) 이미 올린 글과 너무 비슷해서 올리지 않았어요.")
        return "failed", title, ""

    score, issues = result.get("score"), result.get("issues") or []
    min_q = float(os.environ.get("PUBLISH_MIN_QUALITY", "0.7"))
    passed = score is not None and score >= min_q and result.get("clean", True)
    status = "publish" if passed else "draft"
    slug = re.sub(r"-{2,}", "-", re.sub(r"[^a-z0-9-]", "", str(plan.get("slug", "")).lower().replace(" ", "-"))).strip("-") or None
    score_text = "검수 실패" if score is None else f"{score:.2f}"
    kicker = {"guide": "GUIDE", "comparison": "COMPARE", "analysis": "ANALYSIS", "issue": "ISSUE", "company": "COMPANY"}.get(str(article_type).split("-")[0], "DATA")
    # 12-09: 다시 쓰기는 늘 임시글로 남기고 표지는 그대로 - 판마다 표지를 만들면 제목이 바뀔 때마다 그림을 하나씩 차지함(884 한 편이 7장)
    featured = None if target else media_engine.featured_card_id(title, os.environ.get("BLOG_CATEGORY", "etf"), kicker)
    if target and passed:         # 12-09: 통과해도 원래 글을 덮지 않는다 - 최고 판 임시글 → 회장 확인 뒤 공개(공개 글이 임시글로 바뀌던 위험도 막음)
        keep = _keep_best_draft(target[0], title, body, tags, log)
        if keep == target[0]:
            _retire_old_fixes(target[0])
        log.finish(status="passed_draft", reason="다시 쓴 판 통과 - 임시글로(회장 확인 뒤 공개)", title=title, score=score,
                   issues=issues[:8], post_id=keep, url=f"https://ondo99.com/?p={keep}" if keep else None)
        _telegram_send_message(f"📝 다시 쓴 판 통과 → 임시글 {keep} (원래 {replace_url})\n품질 점수: {score_text}\n{log.summary_line()}")
        return "draft", title, f"https://ondo99.com/?p={keep}" if keep else ""
    if target and not passed:     # 다시 쓴 판이 기준 미달이면 원래 글은 건드리지 않는다
        keep = _keep_best_draft(target[0], title, body, tags, log)
        log.finish(status="failed", reason="다시 쓴 판이 기준 미달 - 원래 글 유지", title=title, score=score,
                   issues=issues[:8], post_id=keep, url=f"https://ondo99.com/?p={keep}" if keep else None)
        issues_text = "\n".join(f"- {i}" for i in issues[:6]) or "- (지적 내용 없음)"
        _telegram_send_message(f"📝 다시 쓰기 결과가 기준에 못 미쳐서 원래 글은 그대로 뒀어요\n{replace_url}\n"
                               f"품질 점수: {score_text} (기준 {min_q})\n남은 지적:\n{issues_text}\n{log.summary_line()}")
        return "failed", title, ""
    if target:
        import blog_engine
        post_id = target[0]
        # 자동 발행이 꺼져 있으면 다시 쓴 글도 임시글로 둔다(기록부에 "발행됨"으로 잘못 남던 문제도 함께 해결)
        blog_engine.LAST_FORCED_DRAFT = not blog_engine.auto_publish_enabled()
        ok = wp_update_post(post_id, title=title, content=body, tags=tags, featured_image=featured,
                            excerpt=blog_engine.make_excerpt(body) or None,
                            # 11-19: 임시글 자리에 다시 써서 기준을 통과하면 공개로(전엔 None이라 임시글로 남았는데 기록엔 '공개'로 찍힘 - 보수 가이드 ?p=705)
                            status="draft" if blog_engine.LAST_FORCED_DRAFT else "publish")
        url = replace_url if ok else "글 바꾸기 실패(위 로그 참고)"
        blog_engine.LAST_PUBLISHED_POST_ID = post_id
        log.step("다시 쓰기", post_id=post_id, url=replace_url, ok=ok)
        if ok:
            _retire_old_fixes(post_id)
    else:
        ok, url = publish_to_wordpress(title, body, tags=tags, status=status, slug=slug, featured_image=featured)
    score_text = "검수 실패" if score is None else f"{score:.2f}"
    if not ok:
        log.finish(status="failed", reason=f"워드프레스 업로드 실패: {str(url)[:200]}", title=title, score=score)
        _telegram_send_message(f"⚠️ [{kind_label}] '{title}' 업로드 실패: {str(url)[:200]}")
        return "failed", title, ""

    meta = dict(meta or {})
    meta.update({"article_type": article_type, "topic_id": topic_id})
    if picks:
        meta["visuals"] = [p["id"] for p in picks]
    import blog_engine as _be
    _register_article(title, body, status="published" if status == "publish" and not _be.LAST_FORCED_DRAFT else "draft",
                      notes=f"{article_type} ({score_text})", version=1, extra_data={**(extra_data or {}), "_meta": meta}, url=url)
    # 기록부 결과: 검토는 통과했지만 자동 발행이 꺼져 임시글로 간 것은 "passed_draft"(주간 리포트가 '발행'으로 세지 않게)
    log.finish(status="passed_draft" if status == "publish" and _be.LAST_FORCED_DRAFT else status,
               title=title, url=url, score=score, issues=issues[:8])
    import blog_engine
    if status == "publish" and blog_engine.LAST_FORCED_DRAFT:
        _telegram_send_message(f"🟢 [{kind_label}] 검토 통과 - 자동 발행이 꺼져 있어서 임시글로 올렸어요\n{title}\n{url}\n"
                               f"품질 점수: {score_text}\n워드프레스에서 읽어보고 괜찮으면 공개해주세요.\n{log.summary_line()}")
        media_engine.send_image_prompt(blog_engine.LAST_PUBLISHED_POST_ID, title,
                                       os.environ.get("BLOG_CATEGORY", "etf"), url, slots=slots)
    elif status == "publish":
        _telegram_send_message(f"✅ [{kind_label}] 발행 완료\n{title}\n{url}\n품질 점수: {score_text}\n{log.summary_line()}")
        media_engine.send_image_prompt(blog_engine.LAST_PUBLISHED_POST_ID, title,
                                       os.environ.get("BLOG_CATEGORY", "etf"), url, slots=slots)
    else:
        issues_text = "\n".join(f"- {i}" for i in issues[:6]) or "- (지적 내용 없음)"
        _telegram_send_message(f"📝 [{kind_label}] 임시글로만 올렸어요 (공개 안 됨)\n제목: {title}\n"
                               f"품질 점수: {score_text} (기준 {min_q})\n남은 지적:\n{issues_text}\n{log.summary_line()}")
    return status, title, url


# ============================================================
# 분야별 발굴기 - 후보: {category, topic_key, title_seed, facts_text, news, score, reason, source_note}
# ============================================================

# ------------------------------------------------------------
# 두 번째 글 공식 자료(2026-11-08): 트렌드·신기술·바이오가 뉴스 제목·기사 발췌만으로 쓰이던 것을 막는다.
# 성적표 결과 - 뉴스만으로 쓴 글은 점수가 높아도 독자 가치 2/5·코드 계산 숫자 0개('가치 없는 콘텐츠'에 가까움).
# 자료가 비면 그 후보는 쓰지 않는다(인구사회와 같은 원칙).
# ------------------------------------------------------------
CT_URL = "https://clinicaltrials.gov/api/v2/studies"
OPENALEX_URL = "https://api.openalex.org/works"


def _ct_count(**params):
    """임상시험 등록소(ClinicalTrials.gov)에서 조건에 맞는 임상 건수. 실패하면 None."""
    try:
        r = requests.get(CT_URL, params={"countTotal": "true", "pageSize": 1, "format": "json", **params},
                         headers=UA, timeout=(8, 20))
        if not r.ok:
            return None
        n = r.json().get("totalCount")
        return int(n) if n is not None else None
    except Exception as e:
        print(f"ℹ️ 임상시험 등록소 조회 실패: {type(e).__name__}")
        return None


def _series_line(label, ys, unit):
    """연도별 숫자를 '줄글 나열'이 아닌 요약 한 줄로(2026-11-09). 자료에 '2021년 5건, 2022년 2건, …'을 주면 작가가 그대로 옮겨
    교열의 '연도별 숫자 줄글 나열'에 막혔다(바이오 시험 3판). 처음·마지막·가장 많던 해·적던 해만 준다."""
    a, b = ys[0], ys[-1]
    hi, lo = max(ys, key=lambda x: x[1]), min(ys, key=lambda x: x[1])
    ch = "같음(변화 없음)" if a[1] == b[1] else f"{(b[1] / a[1] - 1) * 100:+.1f}%" if a[1] else "비교 불가"
    return (f"- {label}({a[0]}~{b[0]}년, 코드 요약 - 처음·마지막·가장 많던 해·적던 해): {a[0]}년 {a[1]:,}{unit} → {b[0]}년 {b[1]:,}{unit}"
            f"({ch}), 가장 많던 해 {hi[0]}년 {hi[1]:,}{unit}, 가장 적던 해 {lo[0]}년 {lo[1]:,}{unit}")


_MOVE = re.compile(r"(rose|jumped|climbed|gained|surged|soared|fell|dropped|declined|slid|sank|tumbled|plunged)\s+(\d+(?:\.\d+)?)%"
                   r"\s+to\s+\$?([\d,]+(?:\.\d+)?)[^.]{0,120}?\bfrom\b[^$\d.]{0,40}\$?([\d,]+(?:\.\d+)?)", re.I)


def number_conflicts(text):
    """원문 기사 안에서 '올라/내려 X% … to $A … from $B'의 방향·변동률이 서로 맞지 않는 문장을 찾는다(2026-11-09).
    Vir 기사: 'shares rose 17% to $14.25 … from a Friday closing price of $21.21' - 내렸는데 '상승'. 작가·검토가 세 판 내내 오르락내리락했다."""
    out = []
    for m in _MOVE.finditer(text or ""):
        verb, pct, to_v, from_v = m.group(1).lower(), float(m.group(2)), float(m.group(3).replace(",", "")), float(m.group(4).replace(",", ""))
        if not from_v:
            continue
        real = (to_v / from_v - 1) * 100
        up = verb in ("rose", "jumped", "climbed", "gained", "surged", "soared")
        if (real > 0) != up or abs(abs(real) - pct) > max(1.5, pct * 0.15):
            out.append(f"'{m.group(0)[:120]}' - 실제 계산 {real:+.1f}%")
    return out


def _conflict_note(body):
    c = number_conflicts(body)
    return ("[원문 숫자 확인 - 코드 대조] 원문 기사 안의 숫자가 서로 맞지 않습니다(기사 오류로 보임). 이 숫자들은 본문에 쓰지 마세요: "
            + " / ".join(c) + "\n\n") if c else ""


def clinical_trials_block(condition, intervention="", label="", intervention_label=""):
    """질환(영어) 기준 임상 등록 현황 + 코드 계산(모집 중 비율·3상 비율·연도별 새 임상 증감)."""
    condition = str(condition or "").strip()
    if not condition:
        return ""
    q = {"query.cond": condition}
    total = _ct_count(**q)
    if not total:
        return ""
    rec = _ct_count(**q, **{"filter.overallStatus": "RECRUITING"})
    p3 = _ct_count(**q, **{"filter.advanced": "AREA[Phase]PHASE3"})
    y = datetime.now().year
    years = [(yy, _ct_count(**q, **{"filter.advanced": f"AREA[StartDate]RANGE[{yy}-01-01,{yy}-12-31]"}))
             for yy in range(y - 5, y)]
    lines = [f"[공식 자료 - 미국 국립보건원 임상시험 등록소(ClinicalTrials.gov), 질환 '{label or condition}', "
             f"{datetime.now():%Y-%m-%d} 조회. 전 세계에서 등록된 임상 기준]",
             f"- 등록된 임상시험 전체: {total:,}건"]
    if rec is not None:
        lines.append(f"- 지금 참가자를 모집 중인 임상: {rec:,}건(전체의 {rec / total * 100:.1f}%, 코드 계산)")
    if p3 is not None:
        lines.append(f"- 3상(허가 신청 직전 단계) 임상: {p3:,}건(전체의 {p3 / total * 100:.1f}%, 코드 계산)")
    ys = [(a, b) for a, b in years if b is not None]
    if len(ys) >= 3 and ys[0][1]:
        lines.append(_series_line("해마다 새로 시작한 임상 수", ys, "건"))
    intervention = str(intervention or "").strip()
    if intervention:
        # 11-18: 예전엔 질환 조건 없이 약 이름만으로 셌는데(로슈 337건 = 모든 질환), 질환 전체 건수 바로 옆에 있어 작가가
        # '유방암 임상 중 337건'으로 잘못 씀 → 이 질환 안에서만 세고, 그 질환 임상 중 비율을 코드가 계산(이 글만의 숫자).
        n = _ct_count(**q, **{"query.intr": intervention})
        if n:
            # 11-11: 특정 약 소식이면 질환 전체의 모집 중·3상·연도별 건수는 곁가지 - 작가가 다 옮겨 '신약 소식과 무관한 전 세계 임상 통계를
            # 장황하게'(독자 편집 '중요', 바이오 재개 시험 ?p=452). 그 약 임상 수 + 질환 전체 건수(규모 비교용)만 남긴다.
            lines = lines[:2] + [f"- 이 질환 임상 중 이 약·치료법('{intervention_label or intervention}')이 들어간 임상: {n:,}건"
                                 f"(이 질환 전체의 {n / total * 100:.1f}%, 코드 계산)"]
    lines.append("- 읽는 법: 등록 건수는 연구가 얼마나 활발한지를 보여 줄 뿐, 효과나 안전성을 뜻하지 않습니다.")
    return "\n".join(lines) + "\n"


def _openalex(params):
    """OpenAlex(전 세계 학술 논문 공개 색인, 키 없음) 조회. 실패하면 None(원인은 화면에)."""
    try:
        r = requests.get(OPENALEX_URL, params=params, headers=UA, timeout=(8, 25))
        if not r.ok:
            print(f"ℹ️ OpenAlex 상태 {r.status_code}: {r.text[:150]}")
            return None
        return r.json()
    except Exception as e:
        print(f"ℹ️ OpenAlex 조회 실패: {type(e).__name__}: {str(e)[:120]}")
        return None


def papers_block(keyword, label=""):
    """기술 검색어(영어)의 연도별 논문 수 + 코드 계산(5년 증감·올해 같은 기간 비교).
    2026-11-08: arXiv(물리·컴퓨터 분야만, 요청 7번)는 깃허브에서 결과가 안 나와 OpenAlex(전 분야, 연도별 한 번에)로 바꿈."""
    keyword = str(keyword or "").strip()
    if not keyword:
        return ""
    now = datetime.now()
    y = now.year
    # 제목·초록에서만 찾는다('search'는 본문 전체까지 찾아 숫자가 부풀고 자료 이름표 '제목·초록 기준'과 어긋남, 2026-11-08 점검)
    q = f"title_and_abstract.search:{keyword.replace(',', ' ')}"
    d = _openalex({"filter": q, "group_by": "publication_year", "per_page": 200})
    if not d:
        return ""
    counts = {}
    for g in d.get("group_by") or []:
        try:
            counts[int(g.get("key"))] = int(g.get("count"))
        except (TypeError, ValueError):
            continue
    ys = [(yy, counts.get(yy, 0)) for yy in range(y - 5, y)]
    if not any(b for _, b in ys):
        return ""
    md = f"{now:%m-%d}"

    def _n(a, b):
        r = _openalex({"filter": f"{q},from_publication_date:{a},to_publication_date:{b}", "per_page": 1})
        return (r or {}).get("meta", {}).get("count")
    this, last = _n(f"{y}-01-01", f"{y}-{md}"), _n(f"{y - 1}-01-01", f"{y - 1}-{md}")
    # 자료에 영어 검색어를 그대로 보이면 작가가 본문에 옮겨 써 교열 '영어 단어'로 막힘(11-08 신기술 'lunar') → 한국어 이름을 보인다
    lines = [f"[공식 자료 - 학술 논문 공개 색인 OpenAlex, 주제 '{label or keyword}'(영어 논문의 제목·초록에서 찾음), {now:%Y-%m-%d} 조회]",
             _series_line("해마다 나온 논문 수", ys, "편")]
    if this is not None and last:
        lines.append(f"- 올해 1월 1일~{now.month}월 {now.day}일 {this:,}편, 작년 같은 기간 {last:,}편 → "
                     f"{(this / last - 1) * 100:+.1f}%(코드 계산)")
    lines.append("- 읽는 법: 논문 수는 연구 관심의 크기일 뿐 기술의 완성도나 상용화 시점을 뜻하지 않습니다. "
                 "최근 논문은 색인에 늦게 올라와 올해 숫자는 나중에 늘어날 수 있습니다.")
    return "\n".join(lines) + "\n"


def trend_interest_block(kw, interest):
    """구글 검색 관심도 시계열에서 코드 계산(최고점 대비 지금·최근 평균 ÷ 기간 평균·처음 2주 대비 마지막 2주)."""
    series = [float(v) for v in (interest or {}).get("series") or [] if v is not None]
    if len(series) < 20 or max(series) <= 0:
        return ""
    peak = max(series)
    avg = sum(series) / len(series)
    head, tail = series[:14], series[-14:]
    h, t = sum(head) / len(head), sum(tail) / len(tail)
    recent = sum(series[-7:]) / 7
    lines = [f"[검색 관심도 - 구글 트렌드(한국), '{kw}', 최근 3개월. 0~100은 이 기간 최고점을 100으로 둔 상대값]",
             f"- 지금 값은 3개월 최고점의 {series[-1] / peak * 100:.0f}%(코드 계산)",
             f"- 최근 7개 측정값 평균은 3개월 평균의 {recent / avg:.1f}배(코드 계산)" if avg else "",
             (f"- 처음 2주 평균 {h:.1f} → 마지막 2주 평균 {t:.1f}({(t / h - 1) * 100:+.0f}%, 코드 계산)" if h
              else f"- 처음 2주에는 관심도가 거의 0이었고 마지막 2주 평균은 {t:.1f}(코드 계산)"),
             "- 읽는 법: 상대값이라 검색한 사람 수가 아니며, 다른 검색어와 숫자를 직접 비교하면 안 됩니다."]
    return "\n".join(l for l in lines if l) + "\n"


# ------------------------------------------------------------
# 독자가 실제로 검색하는 말(2026-11-08): 경쟁 글 비교 결과 - 상위 글은 FAQ에 실제 검색 질문을 10개 안팎 둠.
# 분량을 억지로 늘리지 않고, 자동완성에 나오는 말 가운데 자료로 답할 수 있는 것만 FAQ에 쓰게 한다.
# 비교한 방법: 구글 '함께 묻는 질문'(검색 결과 화면을 긁어야 해 불안정·유료 API) / 구글·네이버 자동완성(무료, 키 없음) → 자동완성 둘을 합침.
# ------------------------------------------------------------
GOOGLE_SUGGEST_URL = "https://suggestqueries.google.com/complete/search"
NAVER_SUGGEST_URL = "https://ac.search.naver.com/nx/ac"
_SUGGEST_TAILS = ["", " 왜", " 장기", " 단점", " 차이", " 세금"]
# 커뮤니티 이름·추천·무료 같은 말은 질문이 아니라 검색 습관이라 뺀다(2026-11-08 점검: '디시', '교육 무료')
_SUGGEST_NOISE = re.compile(r"디시|갤러리|더쿠|클리앙|뽐뿌|나무위키|추천|무료|순위|주가|전망|사이트|어플|앱")


def _suggest_google(q):
    try:
        r = requests.get(GOOGLE_SUGGEST_URL, params={"client": "firefox", "hl": "ko", "gl": "kr", "q": q},
                         headers=UA, timeout=(5, 10))
        data = r.json() if r.ok else []
        return [str(x) for x in (data[1] if len(data) > 1 else [])]
    except Exception as e:
        print(f"ℹ️ 구글 자동완성 실패: {type(e).__name__}")
        return []


def _suggest_naver(q):
    try:
        r = requests.get(NAVER_SUGGEST_URL, params={"q": q, "st": 100, "r_format": "json", "q_enc": "utf-8",
                                                    "r_enc": "utf-8", "frm": "nv"}, headers=UA, timeout=(5, 10))
        items = (r.json().get("items") or [[]])[0] if r.ok else []
        return [str(it[0] if isinstance(it, list) else it) for it in items]
    except Exception as e:
        print(f"ℹ️ 네이버 자동완성 실패: {type(e).__name__}")
        return []


def _answerable(q, seed, facts):
    """자동완성 말 중 seed 말고 남는 낱말이 자료에 나오는가(자료로 답할 수 있을 가능성). facts가 없으면 통과."""
    if not facts:
        return True
    rest = [w for w in re.findall(r"[가-힣A-Za-z]{2,}", q) if w.lower() not in seed.lower()]
    return not rest or any(w in facts for w in rest)


def search_questions_block(seed, limit=12, facts=""):
    """seed(짧은 검색어)로 구글·네이버 자동완성을 모아 자료 블록으로. 없으면 "".
    facts를 주면 자료에 근거 낱말이 있는 것만 남긴다(11-08: 환율·인구사회 글에서 '환전 시점'·'법무부 통계와 차이' 같은
    자료로 답 못 하는 검색어를 작가가 FAQ로 써서 '치명' - '답할 수 없으면 넣지 말라'는 말만으로는 부족)."""
    seed = str(seed or "").strip()
    if not seed:
        return ""
    seen, out = {re.sub(r"\s+", "", seed).lower()}, []
    for tail in _SUGGEST_TAILS:
        for s in _suggest_google(seed + tail) + _suggest_naver(seed + tail):
            key = re.sub(r"\s+", "", s).lower()
            if _SUGGEST_NOISE.search(s) or not _answerable(s, seed, facts):
                continue
            if key in seen or len(s) < len(seed) + 2 or len(s) > 30:
                continue
            seen.add(key)
            out.append(s.strip())
        if len(out) >= limit:
            break
    if len(out) < 3:
        return ""
    return (f"[독자가 실제로 검색하는 말 - 구글·네이버 자동완성 '{seed}', {datetime.now():%Y-%m-%d}. 사실 자료가 아님. "
            "'자주 묻는 질문'은 여기서 고르되 위 자료로 답할 수 있는 것만 자연스러운 질문 문장으로 쓰고, 답할 자료가 없으면 넣지 마세요. "
            "검색어 문구를 그대로 제목·본문에 끼워 넣지 마세요]\n" + "\n".join(f"- {x}" for x in out[:limit]) + "\n")


_TREND_EXCLUDE_HINT = "사람 이름(연예인·정치인·운동선수 포함), 사건사고·범죄·재난·사망, 정치·선거, 스포츠 경기 결과, 특정 방송 회차"


def _naver_article(url, limit):
    """네이버 뉴스 기사(n.news.naver.com) 본문·언론사. 못 읽으면 ("", "")."""
    try:
        from bs4 import BeautifulSoup
        r = requests.get(url, headers=UA, timeout=12)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "html.parser")
        box = soup.select_one("#dic_area") or soup.select_one("#newsct_article")
        txt = re.sub(r"\s+", " ", box.get_text(" ", strip=True)) if box else ""
        m = soup.find("meta", attrs={"property": "og:article:author"})
        src = (m.get("content", "") if m else "").split("|")[0].strip()
        return (txt[:limit], src) if len(txt) > 200 else ("", "")
    except Exception:
        return "", ""


def _trend_bodies(kw, need=3, limit=1200):
    """12-02: 트렌드 검색어의 기사 본문 발췌 [(언론, 본문)]. 구글 뉴스 주소는 원문으로 안 풀려(dry:trend 0개) 네이버 뉴스 검색의 기사 주소를 읽음."""
    urls = []
    for base, where in (("https://search.naver.com/search.naver", "news"), ("https://m.search.naver.com/search.naver", "m_news")):
        try:
            r = requests.get(base, headers=UA, timeout=12, params={"where": where, "query": kw, "sort": "1"})
            found = re.findall(r"https?://(?:n|m)\.news\.naver\.com/(?:mnews/)?article/(\d+)/(\d+)", r.text)
            print(f"ℹ️ 네이버 뉴스 검색({where}) '{kw}': 상태 {r.status_code}, {len(r.text):,}자, 기사 주소 {len(set(found))}개")
            urls += [f"https://n.news.naver.com/mnews/article/{a}/{b}" for a, b in found]
        except Exception as e:
            print(f"ℹ️ 네이버 뉴스 검색 실패({where}): {type(e).__name__}")
        if urls:
            break
    urls = list(dict.fromkeys(urls))
    out = []
    for u in urls[:8]:
        txt, src = _naver_article(u, limit)
        if not txt and not out:
            print(f"ℹ️ 기사 본문 못 읽음: {u}")
        if txt:
            out.append((src or "네이버 뉴스", txt))
        if len(out) >= need:
            break
    return out


def discover_trend():
    import trend_engine
    words = trend_engine.get_trending_searches("KR")[:40]
    if not words:
        return []
    picks = (_ask_json(
        "아래는 오늘 한국의 구글 급상승 검색어입니다. 블로그 '트렌드' 글로 쓸 만한 것만 최대 3개 고르세요.\n"
        f"[제외] {_TREND_EXCLUDE_HINT}\n"
        "[좋은 예] 생활·소비·음식·여행·건강 습관·신기술 제품·문화 현상처럼 '왜 사람들이 관심을 갖는지' 설명할 수 있는 주제\n"
        f"검색어: {', '.join(words)}\n"
        'JSON으로만: {"picks": [{"keyword": "검색어 그대로", "why": "쓸 만한 이유 한 문장"}]} (없으면 빈 배열)') or {}).get("picks", [])
    out = []
    for p in picks[:3]:
        kw = str(p.get("keyword", "")).strip()
        if not kw or kw not in words:
            continue
        interest = trend_engine.get_interest([kw], geo="KR", timeframe="today 3-m").get(kw)
        news = google_news(kw, 6)
        if len(news) < 3:
            continue
        block = trend_interest_block(kw, interest)
        if not block:
            continue                   # 검색 관심도 자료가 없으면 뉴스 제목만으로는 쓰지 않는다(2026-11-08)
        momentum = interest["momentum_pct"]
        bodies = _trend_bodies(kw)
        if len(bodies) < 2:
            # 12-02 임금피크제(1152): 관심도 3줄 + 기사 제목만으로 쓰니 원인·전망을 지어내 미달(0.76) - 본문 2개 미만이면 쓰지 않음
            print(f"ℹ️ 트렌드 '{kw}' 건너뜀: 기사 본문을 {len(bodies)}개만 확인(2개 필요)")
            continue
        facts = (f"[사실 자료]\n- 구글 급상승 검색어(한국, {datetime.now():%Y-%m-%d})에 '{kw}'가 올랐습니다.\n{block}"
                 + f"[관련 뉴스 - 제목]\n{_news_block(news)}\n"
                 + "[기사 본문 발췌 - 원인·전망은 이 안에 있는 것만 쓸 것(출처 언론명을 함께)]\n"
                 + "\n".join(f"- ({src}) {txt}" for src, txt in bodies) + "\n")
        series = (interest or {}).get("series") or []
        chart = ({"title": f"'{kw}' 구글 검색 관심도 (최근 3개월)", "unit": "", "kind": "line",
                  "source": "Google Trends (기간 내 최고점 = 100인 상대지수)", "values": series,
                  "labels": ["3개월 전"] + [""] * (len(series) - 2) + ["최근"]} if len(series) >= 10 else None)
        out.append({"category": "trend", "topic_key": f"trend:{_slug(kw)}", "chart": chart, "search_seed": kw,
                    "title_seed": f"요즘 '{kw}'에 관심이 몰리는 이유",
                    "facts_text": facts, "news": news, "score": 1.0 + min(max(momentum, 0) / 100, 1.0),
                    "reason": f"구글 급상승 검색어 '{kw}' - {p.get('why', '')}", "source_note": "구글 트렌드, 구글 뉴스"})
    return out


_TECH_FEEDS = ["https://www.technologyreview.com/feed/", "https://spectrum.ieee.org/feeds/feed.rss",
               "https://feeds.arstechnica.com/arstechnica/technology-lab", "https://techcrunch.com/feed/"]


_MONEY_NEWS = re.compile(r"\b(raises?|raised|funding|debut fund|new fund|series [a-e]\b|valuation|acquires?|acquisition|ipo|layoffs?)\b", re.I)


_EN_AMOUNT = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s*(trillion|billion|million)\b", re.I)


def _ko_amount(n):
    """1_234_500_000 → '12억 3,450만'(만 단위 아래는 버림)."""
    n = int(round(n))
    jo, rest = divmod(n, 10 ** 12)
    eok, rest = divmod(rest, 10 ** 8)
    man = rest // 10 ** 4
    parts = [f"{jo:,}조" if jo else "", f"{eok:,}억" if eok else "", f"{man:,}만" if man else ""]
    return " ".join(p for p in parts if p) or f"{n:,}"


def ko_amounts(text):
    """영어 원문의 '$0.4 billion' 뒤에 '(약 4억)'처럼 한국식 읽기를 붙인다(11-18 신기술: 작가가 $0.4 billion을 '0.4억 달러'로
    잘못 옮겨 '치명' - 원유 재고 '천 배럴'에 읽는 단위를 붙여 막은 것과 같은 방법). 원문 숫자는 그대로 둔다."""
    scale = {"trillion": 10 ** 12, "billion": 10 ** 9, "million": 10 ** 6}
    return _EN_AMOUNT.sub(lambda m: f"{m.group(0)}(약 {_ko_amount(float(m.group(1).replace(',', '')) * scale[m.group(2).lower()])})", text or "")


def _recent_keys(code):
    """반복 금지 기간 안에 이미 쓴 topic_key 집합(시험 임시글 포함)."""
    _, keys = _category_history(code)
    days = CATEGORIES[code]["repeat_days"]
    return {k for k, dt in keys.items() if (datetime.now() - dt).days < days}


def _pick_tech(items):
    if not items:
        return None, {}
    listing = "\n".join(f"{i}. [{it['source']}] {it['title']}" for i, it in enumerate(items))
    pick = _ask_json(
        "아래 기술 기사 중 '신기술·특허' 블로그 글로 가장 좋은 1개를 고르세요. 신제품 할인·리뷰·인사 소식보다 "
        "AI·로봇·우주·반도체·에너지 기술·바이오 기술·특허처럼 의미가 오래가는 기술 변화를 우선하세요. 투자 유치·펀드·인수 소식은 피하세요.\n"
        f"{listing}\n"
        'JSON으로만: {"index": 번호, "title_ko": "한국어 주제 한 줄", "keywords_ko": "한국어 뉴스 검색어", '
        '"keyword_en": "이 기사의 핵심 기술을 가리키는 영어 용어 1~3단어 - 기사 제목·요약에 실제로 나온 단어로(논문 검색용, 예: solid-state battery)", '
        '"keyword_label_ko": "그 용어의 한국어 이름(예: 고체 배터리)", "why": "이유 한 문장"}') or {}
    try:
        idx = int(pick.get("index"))
        return (items[idx] if idx >= 0 else None), pick
    except (TypeError, ValueError, IndexError):
        return None, pick


def discover_tech():
    # 이미 쓴 기사는 AI가 고르기 전에 뺀다(11-18: 쓴 기사를 또 골라 choose_topic이 반복 금지로 버리면 그날 신기술 후보가 0 -
    # 시험에서도 같은 광학 컴퓨팅 기사만 거듭 골라짐). 다음으로 좋은 기사가 골라지게.
    recent = _recent_keys("tech")
    items = [i for f in _TECH_FEEDS for i in fetch_feed(f, 3) if f"tech:{_slug(i['title'])}" not in recent]
    # 투자 유치·펀드 결성·인수 소식은 '돈 얘기'라 기술 설명 자료가 얇다(11-12 시험: TechCrunch 'Proximal Ventures raises debut fund' →
    # 통과했지만 가치 0.6 - '제목 질문에 답함'·'용어 풀이' 빠짐). 기술 소식이 하나라도 있으면 뺀다.
    tech_only = [i for i in items if not _MONEY_NEWS.search(i["title"])]
    items = (tech_only or items)[:40]
    # 요약에 광고 표시가 없어도 본문 첫머리에 있을 수 있다 → 고른 기사가 광고면 빼고 한 번 더 고른다(최대 2번)
    for _ in range(2):
        it, pick = _pick_tech(items)
        if not it:
            return []
        body = scrape_text(it["url"]) or it["summary"]
        if not is_sponsored(body):
            break
        print(f"ℹ️ 신기술: 광고 기사라 빼고 다시 고름 - {it['title']}")
        items = [x for x in items if x is not it]
    else:
        return []
    # 검색어가 기사와 맞는지 코드가 확인(11-08 첫 시험: 화성 위성 착륙 기사에 'lunar landing' 논문 수 → '주제와 무관한 일반론'·'치명')
    kw = str(pick.get("keyword_en") or "").strip()
    src = f"{it['title']} {it.get('summary', '')} {body}".lower()
    # 낱말 하나만 맞아도 통과시켰더니 'lunar landing'이 'landing' 하나로 통과(11-08 재시험) → 모든 낱말이 기사에 있어야 함
    if not kw or not all(w in src for w in re.findall(r"[a-z]{4,}", kw.lower())):
        print(f"ℹ️ 신기술: 논문 검색어 '{kw}'가 기사에 없음 - 자료가 기사와 안 맞아 쓰지 않음")
        return []
    papers = papers_block(kw, pick.get("keyword_label_ko", ""))
    if not papers:
        return []                      # 논문 수 자료가 없으면 기사 한 편 옮겨 쓰기가 되므로 쓰지 않는다(2026-11-08)
    news = [{"title": it["title"], "url": it["url"], "source": it["source"]}] + google_news(pick.get("keywords_ko") or it["title"], 4)
    facts = (f"[사실 자료 - 원문 기사]\n제목: {it['title']} ({it['source']}, {it['url']})\n본문 발췌: {ko_amounts(body)}\n\n" + _conflict_note(body)
             + f"{papers}\n[관련 뉴스 - 제목만 확인됨(기사 본문은 확인 안 됨)]\n{_news_block(news[1:])}\n")
    return [{"category": "tech", "topic_key": f"tech:{_slug(it['title'])}", "title_seed": pick.get("title_ko") or it["title"],
             "search_seed": pick.get("keywords_ko", ""),
             "facts_text": facts, "news": news, "score": 1.0, "reason": pick.get("why", ""), "source_note": it["source"]}]


_BIO_FEEDS = ["https://www.fda.gov/about-fda/contact-fda/stay-informed/rss-feeds/press-releases/rss.xml",
              "https://www.fiercebiotech.com/rss/xml", "https://www.biopharmadive.com/feeds/news/"]


def discover_bio():
    recent = _recent_keys("bio")      # 이미 쓴 기사는 고르기 전에 뺀다(신기술과 같은 이유, 11-18)
    items = [i for f in _BIO_FEEDS for i in fetch_feed(f, 3) if f"bio:{_slug(i['title'])}" not in recent]
    if not items:
        return []

    def strength(it):
        t = (it["title"] + " " + it["summary"]).lower()
        if "fda" in t and re.search(r"approv|clear", t):
            return 2.0
        if re.search(r"phase 3|phase iii|topline|pivotal", t):
            return 1.5
        return 1.0
    items.sort(key=strength, reverse=True)
    listing = "\n".join(f"{i}. [{it['source']}] {it['title']}" for i, it in enumerate(items[:25]))
    pick = _ask_json(
        "아래 바이오 소식 중 일반 독자에게 의미 있는 1개를 고르세요. 신약 승인, 주요 임상 결과처럼 사실이 분명한 "
        "소식을 우선하고, 인사·투자유치·소송 소식은 피하세요.\n"
        f"{listing}\n"
        'JSON으로만: {"index": 번호, "title_ko": "한국어 주제 한 줄", "keywords_ko": "한국어 뉴스 검색어", '
        '"condition_en": "대상 질환의 영어 이름 - 기사에 나온 구체적인 질환명 그대로(예: obesity, pterygium. eye disease 같은 넓은 말 말고)", "condition_ko": "그 질환의 한국어 이름(예: 비만)", '
        '"intervention_en": "약·치료법의 영어 성분명(없으면 빈칸)", "intervention_ko": "그 성분의 한국어 표기(없으면 빈칸)", '
        '"why": "이유 한 문장"}') or {}
    try:
        idx = int(pick.get("index"))
        it = items[:25][idx] if idx >= 0 else None
    except (TypeError, ValueError, IndexError):
        it = None
    if not it:
        return []
    body = scrape_text(it["url"]) or it["summary"]
    # 질환 이름이 기사에 실제로 나오는 구체적인 말인지 확인(11-08 첫 시험: 익상편 신약 기사에 'eye disease' 전체 통계 → '다른 글에도 들어갈 일반론')
    cond = str(pick.get("condition_en") or "").strip()
    src = f"{it['title']} {it.get('summary', '')} {body}".lower()
    if not cond or not all(w in src for w in re.findall(r"[a-z]{4,}", cond.lower())):
        print(f"ℹ️ 바이오: 질환 이름 '{cond}'이 기사에 그대로 없음 - 자료가 기사와 안 맞아 쓰지 않음")
        return []
    trials = clinical_trials_block(cond, pick.get("intervention_en"),
                                   pick.get("condition_ko", ""), pick.get("intervention_ko", ""))
    if not trials:
        return []                      # 임상 등록 자료가 없으면 보도자료 옮겨 쓰기가 되므로 쓰지 않는다(2026-11-08)
    news = [{"title": it["title"], "url": it["url"], "source": it["source"]}] + google_news(pick.get("keywords_ko") or it["title"], 4)
    facts = (f"[사실 자료 - 원문]\n제목: {it['title']} ({it['source']}, {it['url']})\n본문 발췌: {ko_amounts(body)}\n\n" + _conflict_note(body)
             + f"{trials}\n[관련 뉴스 - 제목만 확인됨(기사 본문은 확인 안 됨)]\n{_news_block(news[1:])}\n")
    return [{"category": "bio", "topic_key": f"bio:{_slug(it['title'])}", "title_seed": pick.get("title_ko") or it["title"],
             "search_seed": pick.get("keywords_ko", ""),
             "facts_text": facts, "news": news, "score": strength(it), "reason": pick.get("why", ""), "source_note": it["source"]}]


_COMMODITIES = {"CL=F": "WTI 원유", "BZ=F": "브렌트유", "NG=F": "천연가스", "HG=F": "구리",
                "KC=F": "커피", "CC=F": "코코아", "ZW=F": "밀", "ZC=F": "옥수수", "SB=F": "설탕"}
# 선물 가격 단위(야후 파이낸스 기준). 숫자만 주면 "105.28"이 무엇의 가격인지 작가가 알 수 없었다.
_COMMODITY_UNIT = {"CL=F": "달러/배럴", "BZ=F": "달러/배럴", "NG=F": "달러/MMBtu(열량 단위)", "HG=F": "달러/파운드",
                   "KC=F": "센트/파운드", "CC=F": "달러/톤", "ZW=F": "센트/부셸", "ZC=F": "센트/부셸", "SB=F": "센트/파운드"}
# 같이 보여줄 묶음: 원유 글에 커피·코코아까지 9개를 다 주면 글이 산만해졌다(2026-11-02 에너지 시험)
_COMMODITY_GROUP = {"CL=F": "oil", "BZ=F": "oil", "NG=F": "gas", "HG=F": "metal",
                    "KC=F": "soft", "CC=F": "soft", "SB=F": "soft", "ZW=F": "grain", "ZC=F": "grain"}


# 함께 보여줄 비교 가격(2026-11-03): 천연가스 글이 숫자 한 줄뿐이라 같은 숫자를 되풀이했다.
# 미국 가스 글이면 유럽 가스(뉴스에 자주 나옴)를 비교 자료로 준다. 못 가져오면 조용히 건너뜀.
_COMPARE = {"NG=F": [("TTF=F", "유럽 천연가스(네덜란드 TTF)", "유로/MWh")]}

# EIA 주간 재고: (경로, 시리즈, 이름, 단위). 키(EIA_API_KEY)가 없거나 실패하면 빈 문자열.
_EIA_SERIES = {
    "oil": ("petroleum/stoc/wstk", "WCESTUS1", "미국 상업용 원유 재고", "천 배럴"),
    "gas": ("natural-gas/stor/wkly", "NW2_EPG0_SWO_R48_BCF", "미국 천연가스 저장량(본토 48개 주)", "십억 입방피트(Bcf)"),
}


def _eia_weekly(kind):
    """최근 5주 재고와 1년 전 같은 주 값을 계산해 준다(작가가 '재고가 많다/적다'를 숫자로 말할 수 있게)."""
    key = os.environ.get("EIA_API_KEY", "").strip()
    spec = _EIA_SERIES.get(kind)
    if not (key and spec):
        return ""
    route, series, name, unit = spec
    try:
        q = {"api_key": key, "frequency": "weekly", "data[0]": "value", "facets[series][]": series,
             "sort[0][column]": "period", "sort[0][direction]": "desc", "length": 53}
        try:
            r = requests.get(f"https://api.eia.gov/v2/{route}/data/", timeout=20, params=q)
        except requests.exceptions.Timeout:      # 12-02 1140: 시간 초과 한 번에 재고가 통째로 빠짐 → 한 번 더(길게)
            r = requests.get(f"https://api.eia.gov/v2/{route}/data/", timeout=40, params=q)
        rows = r.json().get("response", {}).get("data", [])
        if not rows:
            return ""
        vals = [(x["period"], float(x["value"])) for x in rows if x.get("value") not in (None, "")]
        recent = vals[:5]
        # 11-09: 5주 값을 나열해 주자 작가가 그대로 옮겨 교열 '날짜별 숫자 줄글 나열'에 막힘(에너지 고정 시험) → 최근 값·변화만
        line = (f"- {name}(EIA, {unit}, 코드 요약 - 최근 값과 변화): 최근({recent[0][0]}) {recent[0][1]:,.0f}")
        if len(recent) >= 2:
            line += f", 최근 1주 변화 {recent[0][1] - recent[1][1]:+,.0f}"
        if len(recent) >= 5:
            line += f", 4주 전({recent[4][0]}) 대비 {recent[0][1] - recent[4][1]:+,.0f}"
        if len(vals) >= 53:
            p0, v0 = vals[52]
            line += f", 1년 전({p0}) {v0:,.0f} 대비 {(recent[0][1] / v0 - 1) * 100:+.1f}%"
        if unit.startswith("천 배럴"):
            # 11-08 에너지 시험: '409,760천 배럴'을 작가가 '4억 976만 천 배럴'로 잘못 바꿔 '치명' → 읽는 단위로 코드가 바꿔 준다
            b = recent[0][1] * 1000
            line += f" (최근 값을 읽는 단위로: 약 {b / 1e8:.2f}억 배럴 = {round(b / 1e4):,}만 배럴, 코드 계산)"
        return line + "\n"
    except Exception as e:
        print(f"ℹ️ EIA 조회 실패({kind}): {type(e).__name__}")
    return ""




def _price_stats(h):
    """1년 가격으로 '지금이 1년 범위의 어디쯤인지'를 코드가 계산한다(최고·최저와 그 날짜, 3개월 변화, 1년 평균 대비)."""
    last = float(h.iloc[-1])
    hi, lo = float(h.max()), float(h.min())
    hi_d, lo_d = h.idxmax(), h.idxmin()
    pos = (last - lo) / (hi - lo) * 100 if hi > lo else 50
    m3 = (last / float(h.iloc[-64]) - 1) * 100 if len(h) > 64 else None
    avg = float(h.mean())
    day = lambda d: f"({d:%Y-%m-%d})" if hasattr(d, "strftime") else ""
    out = (f"1년 최고 {hi:,.2f}{day(hi_d)}, 1년 최저 {lo:,.2f}{day(lo_d)}, "
           f"지금은 1년 범위(최저=0%, 최고=100%) 중 {pos:.0f}% 지점, 지금 가격이 1년 평균 {avg:,.2f}보다 {(last / avg - 1) * 100:+.1f}%")
    if m3 is not None:
        out += f", 3개월 {m3:+.1f}%"
        if len(h) > 64:
            # 12-02 1140: 3개월 -3.0%·한 달 -22.0%를 '완만한 조정 뒤 한 달에 집중'으로 거꾸로 읽음 → 둘 사이 관계를 코드가 줌
            m1_ago, m3_ago = float(h.iloc[-22]), float(h.iloc[-64])
            mid = (m1_ago / m3_ago - 1) * 100
            if abs(mid) >= 5:
                out += f" (읽을 점: 한 달 전 가격은 3개월 전보다 {mid:+.1f}% - 그 두 달 동안 {'올랐다가' if mid > 0 else '내렸다가'} 최근 한 달에 움직인 것)"
    return out


# ------------------------------------------------------------
# 국가통계포털(KOSIS) 공식 통계 - 인구·사회 글의 숫자를 뉴스 제목이 아니라 공식 통계에서 가져온다.
# 키(KOSIS_API_KEY)가 없거나 조회가 실패하면 조용히 건너뛰고 예전처럼 뉴스만으로 진행.
# 표 코드는 --check-sources로 깃허브에서 실제 응답을 확인한 것만 쓴다.
# ------------------------------------------------------------
KOSIS_DATA_URL = "https://kosis.kr/openapi/Param/statisticsParameterData.do"
KOSIS_SEARCH_URL = "https://kosis.kr/openapi/statisticsSearch.do"

KOSIS_TABLES = [
    # 표마다 생김새가 다르다: 이 표는 분류1(C1)이 '출생아수(명)', '합계출산율(명)' 같은 지표이고 연 단위.
    {"key": "vital", "name": "출생·사망 통계", "org": "101", "tbl": "DT_1B8000F", "prd": "Y", "n": 10, "main": "출생아수",
     "keywords": ["출생", "출산", "신생아", "사망", "자연감소", "자연증가", "인구동향"]},
    # 월별 인구는 매달 조금씩만 변해서 "새 자료" 주제로는 안 쓰고(반복 글 방지) 근거 자료로만 쓴다.
    {"key": "population", "name": "주민등록인구", "org": "101", "tbl": "DT_1B040A3", "prd": "M", "n": 13, "main": "총인구수",
     "candidate": False,
     "keywords": ["주민등록", "인구 감소", "인구수", "총인구"]},
    {"key": "aged", "name": "고령인구 비율", "org": "101", "tbl": "DT_1YL20631", "prd": "Y", "n": 10, "main": "고령인구비율",
     "terms": "고령인구 = 만 65세 이상 인구. 고령인구비율 = 65세 이상 인구 ÷ 전체 인구 × 100",
     # 국제연합(UN) 분류(통계청 설명 자료에서 쓰는 기준): 글에 '판단 기준'이 없다는 지적(2026-11-03)에 답하는 기준선
     "thresholds": [(7, "고령화사회"), (14, "고령사회"), (20, "초고령사회")],
     "threshold_note": "국제연합(UN) 분류로 65세 이상 인구 비율이 7% 이상이면 고령화사회, 14% 이상이면 고령사회, 20% 이상이면 초고령사회",
     "keywords": ["고령", "노인", "65세", "초고령"]},
    {"key": "single", "name": "1인가구 비율", "org": "101", "tbl": "DT_1YL21161", "prd": "Y", "n": 10, "main": "1인가구비율",
     # 용어 정의를 자료로 준다: 없으면 작가가 기억으로 풀어 써서 확인할 수 없는 문장이 생김(2026-11-03)
     "terms": "통계청 인구주택총조사 기준 '일반가구'는 전체 가구에서 집단가구(기숙사·사회시설 등)와 외국인가구를 뺀 가구, "
              "'1인가구'는 혼자서 살림하는 가구. 1인가구비율 = 1인가구 ÷ 일반가구 × 100",
     "keywords": ["1인 가구", "1인가구", "혼자 사는", "나홀로"]},
    # 외국인주민(행정안전부, KOSIS 기관 110): 이주배경인구 뉴스 글이 뉴스 제목뿐이라 자료가 얇고 확인 안 된 주장이 섞임(2026-11-08)
    # → 근거 자료로만 붙인다(새 주제 후보로는 안 씀). 표 생김새는 11-08 check_sources로 확인함.
    {"key": "foreign", "name": "외국인주민 현황", "org": "110", "tbl": "TX_11025_A000_A", "prd": "Y", "n": 10, "main": "외국인주민 합계",
     "candidate": False,
     # 분류2가 16개(합계·총인구·국적 미취득자와 그 세부·귀화자·자녀·세대수) → 이름을 알아보기 쉽게 바꾸고 글에 쓸 8개만 고른다.
     "rename": {"합계": "외국인주민 합계"},
     "items": ["외국인주민 합계", "한국국적을 가지지 않은 자", "한국국적을 취득한 자", "외국인주민자녀(출생)",
               "외국인근로자", "결혼이민자", "유학생", "외국국적동포"],
     # 같은 표의 '총인구'로 외국인주민 비율을 코드가 계산(뉴스의 "인구의 몇 %"를 확인할 수 있는 숫자)
     "ratio": ("외국인주민 합계", "총인구", "총인구 대비 외국인주민 비율"),
     "max_items": 9,
     # 2026-11-08 점검에서 2024년 2,042,744 + 245,578 + 295,304 = 2,583,626(합계)로 맞는 것을 확인한 정의
     "terms": "이 표(행정안전부)의 외국인주민 합계 = 한국국적을 가지지 않은 자 + 한국국적을 취득한 자(귀화자 등) + 외국인주민자녀(출생). "
              "외국인근로자·결혼이민자·유학생·외국국적동포는 '한국국적을 가지지 않은 자'의 세부 분류",
     # 11-08 재시험: 작가가 법무부·통계청 통계와의 차이, 집계 방식, 자녀 정의를 기억으로 써서 '치명'·'중요'로 떨어짐
     "scope": "이 자료는 행정안전부 '외국인주민 현황' 하나뿐입니다. 법무부 체류외국인 통계·통계청 이주배경인구 통계와의 차이, "
              "집계 방식(기준일·중복 처리·단기 체류 포함 여부), 각 분류의 세부 인정 기준은 자료에 없으니 쓰지 마세요. "
              "다른 통계와 숫자가 다를 수 있다는 점은 '기관마다 집계 기준이 다를 수 있다' 정도로만 말하세요.",
     # 세부 항목 10년 흐름까지 주니 항목마다 같은 모양으로 되풀이(독자 편집 '중요') → 흐름은 합계·비율 2개만
     "trend_n": 2,
     # 판단 기준이 없다는 지적(가치 0.6) → 합계 대비 구성비와 1년 증가율 1위를 코드가 계산
     "shares_of": "외국인주민 합계",
     "keywords": ["이주배경", "이주민", "외국인 주민", "외국인주민", "다문화", "이민", "외국인 근로자", "귀화"]},
]
_KOSIS_NATIONAL = {"전국", "계", "합계", "총계", "전체"}


def _kosis_key():
    return os.environ.get("KOSIS_API_KEY", "").strip()


def kosis_data(org, tbl, prd, n, itm="ALL", objs=None):
    """KOSIS 통계표 조회. 반환: (행 목록 또는 None, 오류 메시지). 키가 든 주소는 절대 출력하지 않는다."""
    key = _kosis_key()
    if not key:
        return None, "KOSIS_API_KEY 없음"
    params = {"method": "getList", "apiKey": key, "format": "json", "jsonVD": "Y", "orgId": org, "tblId": tbl,
              "prdSe": prd, "newEstPrdCnt": n, "itmId": itm}
    params.update(objs or {"objL1": "ALL"})
    # 분류가 여러 단계인 표는 objL2·objL3…까지 보내야 한다(2026-11-08 외국인주민 표: "필수요청변수값 누락(objL)").
    # 표마다 단계 수를 미리 알기 어려워, 그 오류가 나면 한 단계씩 늘려 다시 요청한다(최대 objL4).
    for level in range(1, 5):
        data = None
        for attempt in range(2):   # KOSIS 서버가 가끔 연결을 안 받아서 한 번만 다시 시도
            try:
                data = requests.get(KOSIS_DATA_URL, params=params, headers=UA, timeout=(8, 25)).json()
                break
            except Exception as e:
                if attempt == 1:
                    return None, f"요청 실패({type(e).__name__})"
                time.sleep(5)
        if isinstance(data, dict) and "objL" in str(data.get("errMsg", "")) and not objs and level < 4:
            params[f"objL{level + 1}"] = "ALL"
            continue
        break
    if isinstance(data, dict):
        return None, f"KOSIS 오류 {data.get('err')}: {data.get('errMsg')}"
    return data if isinstance(data, list) else None, ""


def kosis_search(word, count=5):
    key = _kosis_key()
    if not key:
        return []
    try:
        data = requests.get(KOSIS_SEARCH_URL, headers=UA, timeout=(8, 20), params={
            "method": "getList", "apiKey": key, "searchNm": word, "format": "json", "jsonVD": "Y",
            "startCount": 1, "resultCount": count, "sort": "RANK"}).json()
        return data if isinstance(data, list) else []
    except Exception:
        return []


def _num(v):
    try:
        return float(str(v).replace(",", ""))
    except (TypeError, ValueError):
        return None


def _fmt_val(v, unit):
    # 합계출산율(0.75)처럼 작은 값은 반올림하면 뜻이 달라지므로 원래 자릿수(최대 3자리)를 살린다.
    if float(v).is_integer():
        txt = f"{v:,.0f}"
    else:
        txt = (f"{v:,.3f}" if abs(v) < 100 else f"{v:,.1f}").rstrip("0").rstrip(".")
    return f"{txt}{unit}"


def _fmt_period(p, prd):
    p = str(p)
    if prd == "M" and len(p) == 6:
        return f"{p[:4]}년 {int(p[4:])}월"
    if prd == "Q" and len(p) >= 5:
        return f"{p[:4]}년 {p[-1]}분기"
    return f"{p[:4]}년" if prd == "Y" else p


def _kosis_series(rows):
    """항목별 시계열 {(이름, 단위): [(기간, 값)...]}.
    지역 분류가 있는 표는 전국 값만 쓰고, 분류1이 지역이 아니라 지표인 표(예: 출생아수·합계출산율)는
    분류1 이름을 항목 이름으로 쓴다."""
    nat = [r for r in rows if str(r.get("C1_NM", "")).strip() in _KOSIS_NATIONAL or str(r.get("C1", "")) in ("00", "0")]
    use = nat or rows
    one_item = len({r.get("ITM_NM") for r in use}) == 1
    # 분류2·3(예: 외국인주민 표의 '외국인근로자·결혼이민자·귀화자…')이 있으면 이름에 넣는다.
    # 넣지 않으면 같은 이름 칸에 여러 분류 값이 덮어써져 숫자가 뒤섞인다(2026-11-08 check_sources에서 발견).
    # 분류3(예: 합계·남자·여자)은 합계가 있으면 합계만 쓴다 - 성별까지 나누면 항목 이름이 "외국인근로자 남자"처럼 갈라짐.
    c3 = {str(r.get("C3_NM", "")).strip() for r in use}
    if len(c3) > 1 and c3 & _KOSIS_NATIONAL:
        use = [r for r in use if str(r.get("C3_NM", "")).strip() in _KOSIS_NATIONAL]
    sub_lv = [c for c in ("C2_NM", "C3_NM") if len({str(r.get(c, "")).strip() for r in use}) > 1]
    # 세부 분류는 단위가 비어 있을 때가 있어(외국인근로자 = '', 상위 '한국국적을 가지지 않은 자' = '명') 상위 분류 단위를 물려받는다.
    unit_of = {str(r.get("C2")): r.get("UNIT_NM") for r in use if r.get("C2") and r.get("UNIT_NM")}
    def _unit(r):
        u = r.get("UNIT_NM") or ""
        code = str(r.get("C2") or "")
        while not u and len(code) > 1:
            code = code[:-1]
            u = unit_of.get(code, "")
        return u
    out = {}
    for r in use:
        v = _num(r.get("DT"))
        if v is None:
            continue
        sub = " ".join(str(r.get(c, "")).strip() for c in sub_lv).strip()
        if nat:
            name = sub if (sub and one_item) else " - ".join(x for x in (r.get("ITM_NM", ""), sub) if x)
        elif one_item:
            name = " ".join(x for x in (r.get("C1_NM", ""), sub) if x)
        else:
            name = " - ".join(x for x in (r.get("C1_NM", ""), r.get("ITM_NM", ""), sub) if x)
        name = re.sub(r"\s+", " ", re.sub(r"＜br＞|<br\s*/?>", " ", str(name))).strip()
        out.setdefault((name, _unit(r)), {})[str(r.get("PRD_DE"))] = v
    return {k: sorted(v.items()) for k, v in out.items()}


def _kosis_shape(series, table):
    """표마다 정한 이름 바꾸기(rename)·비율 계산(ratio)·고를 항목(items)을 적용한다. 설정이 없으면 그대로."""
    ren = table.get("rename") or {}
    if ren:
        series = {(ren.get(n, n), u): v for (n, u), v in series.items()}
    ratio = table.get("ratio")
    extra = {}
    if ratio:
        num_k, den_k, label = ratio
        num = next((v for (n, _), v in series.items() if n == num_k), None)
        den = next((v for (n, _), v in series.items() if n == den_k), None)
        if num and den:
            dd = dict(den)
            pts = [(p, round(v / dd[p] * 100, 2)) for p, v in num if dd.get(p)]
            if pts:
                extra[(label, "%")] = pts
    if table.get("items"):
        order = {n: i for i, n in enumerate(table["items"])}
        series = dict(sorted(((k, v) for k, v in series.items() if k[0] in order), key=lambda kv: order[kv[0][0]]))
    if extra:
        # 비율은 합계 바로 다음에 둔다(긴 흐름 계산 대상 4개 안에 들어가도록)
        items = list(series.items())
        series = dict(items[:1] + list(extra.items()) + items[1:])
    return series


def kosis_fact_block(table, max_items=8):
    """그 통계표의 최신값·전월·전년 같은 달 비교를 [공식 통계] 블록 글로 만든다. 실패하면 ''."""
    rows, err = kosis_data(table["org"], table["tbl"], table["prd"], table["n"])
    if not rows:
        if err != "KOSIS_API_KEY 없음":
            print(f"ℹ️ KOSIS 조회 실패({table['name']}): {err}")
        return "", None
    series = _kosis_series(rows)
    series = _kosis_shape(series, table)
    lines, summary = [], None
    for (item, unit), pts in list(series.items())[:table.get("max_items", max_items)]:
        if not pts:
            continue
        (lp, lv) = pts[-1]
        line = f"- {item}: {_fmt_period(lp, table['prd'])} {_fmt_val(lv, unit)}"
        if len(pts) >= 2:
            pp, pv = pts[-2]
            line += f" (직전 {_fmt_period(pp, table['prd'])} {_fmt_val(pv, unit)})"
        back = {"M": 12, "Q": 4, "Y": 1}.get(table["prd"], 0)
        if back and len(pts) > back:
            yp, yv = pts[-1 - back]
            # 비율·율(%, 천명당, 합계출산율 등)은 "몇 % 늘었다"가 아니라 "몇 포인트 올랐다"로 비교해야 뜻이 맞다.
            is_rate = unit == "%" or any(k in item for k in ("율", "비율", "천명당", "성비"))
            rel = None
            if is_rate:
                diff = lv - yv
                change = f"{diff:+.3f}".rstrip("0").rstrip(".") + ("%p" if unit == "%" else "")
                line += f", 1년 전({_fmt_period(yp, table['prd'])})보다 {change}"
            elif yv:
                rel = (lv / yv - 1) * 100
                line += f", 1년 전({_fmt_period(yp, table['prd'])}) 대비 {rel:+.1f}%"
            if table.get("main", "") in item and summary is None:
                summary = {"item": item, "period": lp, "value": lv, "unit": unit, "prev": yv,
                           "prev_period": yp, "rel": rel, "is_rate": is_rate, "series": pts,
                           "table_name": rows[0].get("TBL_NM", table["name"])}
        lines.append(line)
    if not lines:
        return "", None
    # 긴 흐름(2026-11-03): 2년치만 주면 같은 숫자 8개를 본문·표·FAQ에서 되풀이했다(사회 글 ?p=253).
    # 주요 항목 몇 개는 기간 전체 흐름과 그 기간의 최고·최저(언제였는지)를 코드가 계산해서 준다.
    trend = []
    # 구성비·증가율 1위(표 설정 shares_of가 있을 때): "4명 중 1명" 같은 판단 숫자를 코드가 계산
    if table.get("shares_of"):
        base = series.get((table["shares_of"], "명")) or next((v for (n, _), v in series.items() if n == table["shares_of"]), None)
        if base:
            bp, bv = base[-1]
            parts, growth = [], []
            for (item, unit), pts in series.items():
                if item == table["shares_of"] or unit == "%" or not pts or pts[-1][0] != bp:
                    continue
                parts.append(f"{item} {pts[-1][1] / bv * 100:.1f}%")
                if len(pts) >= 2 and pts[-2][1]:
                    growth.append((pts[-1][1] / pts[-2][1] - 1) * 100)
                    growth[-1] = (growth[-1], item, pts[-2][0])
            if parts:
                trend.append(f"- {_fmt_period(bp, table['prd'])} {table['shares_of']} 대비 구성비(코드 계산): " + ", ".join(parts))
            if growth:
                g, gi, gp = max(growth)
                trend.append(f"- 1년 전({_fmt_period(gp, table['prd'])}) 대비 증가율이 가장 큰 항목(코드 계산): {gi} {g:+.1f}%")
    for (item, unit), pts in list(series.items())[:table.get("trend_n", 4)]:
        if len(pts) < 3:
            continue
        flow = ", ".join(f"{_fmt_period(p, table['prd'])} {_fmt_val(v, unit)}" for p, v in pts[-10:])
        hp, hv = max(pts[-10:], key=lambda x: x[1])
        lp_, lv_ = min(pts[-10:], key=lambda x: x[1])
        seg = pts[-10:]
        steps = [(seg[i][0], seg[i][1] - seg[i - 1][1]) for i in range(1, len(seg))]
        big = max(steps, key=lambda x: abs(x[1]))
        is_rate = unit == "%" or any(k in item for k in ("율", "비율", "천명당", "성비"))
        big_txt = (f"{big[1]:+.2f}".rstrip("0").rstrip(".") + ("%p" if unit == "%" or "비율" in item else "")) if is_rate \
            else f"{big[1]:+,.0f}"
        trend.append(f"- {item} 흐름: {flow} → 이 기간 최고 {_fmt_period(hp, table['prd'])} {_fmt_val(hv, unit)}, "
                     f"최저 {_fmt_period(lp_, table['prd'])} {_fmt_val(lv_, unit)}, "
                     f"직전 기간 대비 변화가 가장 컸던 때 {_fmt_period(big[0], table['prd'])}({big_txt})")
        # 판단 기준선(예: 고령화사회 7%·고령사회 14%·초고령사회 20%)을 처음 넘은 해를 코드가 계산
        for line_v, label in table.get("thresholds", []) if table.get("main", "") in item else []:
            crossed = next((p for p, v in seg if v >= line_v), None)
            if crossed and seg[0][1] < line_v:
                trend.append(f"  · {label} 기준({line_v}%)을 처음 넘은 해: {_fmt_period(crossed, table['prd'])}")
            elif crossed:
                trend.append(f"  · {label} 기준({line_v}%)은 이 자료 기간 시작({_fmt_period(seg[0][0], table['prd'])}) 전에 이미 넘음")
    if table.get("terms"):
        trend.append(f"- 용어: {table['terms']}")
    if table.get("threshold_note"):
        trend.append(f"- 판단 기준: {table['threshold_note']}")
    if table.get("scope"):
        trend.append(f"- 자료 범위: {table['scope']}")
    if trend:
        lines.append("[긴 흐름 - 위 숫자를 되풀이하지 말고, 지금 값이 이 흐름에서 어디쯤인지 설명할 때 쓰세요]")
        lines += trend
    tbl_nm = rows[0].get("TBL_NM", table["name"])
    head = f"[공식 통계 - 국가통계포털(KOSIS) '{tbl_nm}', 전국 기준. 숫자와 기간은 이 자료 그대로만 쓰세요]"
    return head + "\n" + "\n".join(lines) + "\n", summary


def _kosis_chart(table, sm):
    """KOSIS 요약의 주요 항목 시계열로 차트 설명을 만든다. 점이 2개 미만이면 None."""
    if not sm or len(sm.get("series") or []) < 2:
        return None
    pts = sm["series"][-12:]
    name = re.sub(r"\s*\([^)]*\)\s*$", "", sm["item"])
    unit = sm["unit"] or (re.search(r"\(([^)]*)\)\s*$", sm["item"]) or [None, ""])[1]
    return {"title": f"{name} 추이 (전국)", "unit": unit if unit in ("%", "명", "가구", "건") else "",
            "labels": [_fmt_period(p, table["prd"]) for p, _ in pts], "values": [v for _, v in pts],
            "kind": "bar" if len(pts) <= 6 else "line",
            "source": f"국가통계포털(KOSIS) '{sm.get('table_name', table['name'])}'"}


def _kosis_table_for(text):
    t = str(text)
    return next((tb for tb in KOSIS_TABLES if any(k in t for k in tb["keywords"])), None)


def _check_returns(tickers):
    """1년 수익률을 (가) 지금가 ÷ 1년 기록 첫날 종가, (나) 5년 기록에서 365일 전 종가로 따로 계산해 비교.
    2026-11-03 투자심리 글의 'SCHD 1년 40.70%'가 맞는지 확인하려고 만든 점검(발행 안 함)."""
    import pandas as pd
    import yfinance as yf
    for t in tickers:
        try:
            tk = yf.Ticker(t)
            last = float(tk.fast_info["last_price"])
            h1 = tk.history(period="1y")["Close"].dropna()
            h5 = tk.history(period="5y")["Close"].dropna()
            a = (last / float(h1.iloc[0]) - 1) * 100
            cut = h5.index[-1] - pd.Timedelta(days=365)
            b = (float(h5.iloc[-1]) / float(h5[h5.index <= cut].iloc[-1]) - 1) * 100
            sp = tk.splits
            sp = sp[sp.index >= h5.index[-1] - pd.Timedelta(days=730)] if len(sp) else sp
            print(f"{t}: 지금가 {last:.2f} / 1년 기록 첫날 {h1.index[0]:%Y-%m-%d} {float(h1.iloc[0]):.2f} → (가) {a:+.2f}% / "
                  f"(나) {b:+.2f}% / 차이 {a - b:+.2f}%p / 최근 2년 분할 {dict((f'{k:%Y-%m-%d}', v) for k, v in sp.items()) or '없음'}")
        except Exception as e:
            print(f"{t}: 확인 실패 {type(e).__name__}: {e}")


def _probe_kr_fee_sources(code):
    """국내 ETF 총보수를 어디서 읽을 수 있는지 후보 주소를 차례로 불러 상태와 '보수' 주변 글자를 출력(발행 안 함, 키 없음)."""
    urls = [
        f"https://m.stock.naver.com/api/stock/{code}/integration",
        f"https://m.stock.naver.com/api/stock/{code}/etfAnalysis",
        f"https://navercomp.wisereport.co.kr/v2/ETF/index.aspx?cmp_cd={code}",
        f"https://finance.naver.com/item/coinfo.naver?code={code}",
        f"https://finance.naver.com/item/main.naver?code={code}",
    ]
    hdr = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"}
    try:
        import etf_auto
        print("- 네이버 모바일 종목 자료 항목 전체:", etf_auto._naver_kr_info(code))
    except Exception as e:
        print("- 네이버 모바일 종목 자료 읽기 실패:", type(e).__name__)
    for u in urls:
        try:
            r = requests.get(u, headers=hdr, timeout=(8, 20))
            t = r.text
            hits = [m.start() for m in re.finditer(r"보수", t)][:3]
            around = " | ".join(re.sub(r"\s+", " ", t[max(0, i - 60):i + 80]) for i in hits)
            print(f"- {u}\n  상태 {r.status_code}, 길이 {len(t)}, '보수' {len(hits)}곳: {around[:400]}")
        except Exception as e:
            print(f"- {u}\n  실패 {type(e).__name__}: {e}")


def run_check_sources():
    """깃허브에서 EIA·KOSIS 키가 실제로 작동하는지, 통계표가 어떤 항목을 주는지 점검 (발행 안 함)."""
    print("=== 텔레그램 ===")
    from blog_engine import telegram_diagnose
    telegram_diagnose()
    print("=== 국내 ETF 보수 자료 후보 주소 진단(2026-11-08: 네이버 화면 스크래핑이 깃허브에서 보수를 못 읽음) ===")
    _probe_kr_fee_sources("360750")
    print("=== ETF 1년 수익률 교차 확인(같은 값을 두 방법으로) ===")
    _check_returns(["SCHD", "SPY", "QQQ", "TLT", "VOO"])
    print("=== 두 번째 글 공식 자료(2026-11-08): 임상시험 등록소·OpenAlex 접속 ===")
    print(clinical_trials_block("obesity", "semaglutide") or "임상시험 등록소: 결과 없음(접속 실패?)")
    print(search_questions_block("레버리지 ETF") or "자동완성: 결과 없음(접속 실패?)")
    print(papers_block("solid-state battery") or "OpenAlex: 결과 없음(접속 실패?)")
    print("=== EIA (미국 원유 재고) ===")
    print(_eia_weekly("oil") or "원유: 결과 없음 (키 없음 또는 조회 실패)")
    print(_eia_weekly("gas") or "가스: 결과 없음 (키 없음 또는 조회 실패)")
    print("=== KOSIS 통계표 ===")
    if not _kosis_key():
        print("KOSIS_API_KEY가 없습니다.")
        return
    for tb in KOSIS_TABLES:
        rows, err = kosis_data(tb["org"], tb["tbl"], tb["prd"], tb["n"])
        print(f"\n--- {tb['name']} ({tb['org']}/{tb['tbl']}) ---")
        if not rows:
            print("실패:", err)
            continue
        print("표 이름:", rows[0].get("TBL_NM"), "| 행 수:", len(rows))
        print("항목:", sorted({(r.get("ITM_ID"), r.get("ITM_NM")) for r in rows})[:15])
        print("분류1 예시:", sorted({(r.get("C1"), r.get("C1_NM")) for r in rows})[:8])
        for c in ("C2", "C3"):
            subs = sorted({(str(r.get(c)), str(r.get(f"{c}_NM") or ""), str(r.get("UNIT_NM") or "")) for r in rows if r.get(c)})
            if subs:
                print(f"분류{c[1]} 전체({len(subs)}개):", subs[:30])
        print("기간:", sorted({r.get("PRD_DE") for r in rows})[-3:])
        block, summary = kosis_fact_block(tb)
        print(block or "(사실 블록 만들기 실패)")
        print("요약:", summary)
    print("\n=== 이미지 (만들기만 하고 올리지 않음) ===")
    for label, path in [("대표 이미지 카드", media_engine.make_title_card("점검용 제목: 숫자로 본 우리 사회의 변화", "society")),
                        ("차트", media_engine.make_chart({"title": "점검용 차트", "labels": ["2023년", "2024년", "2025년"],
                                                         "values": [1, 2, 3], "unit": "", "source": "점검"}))]:
        print(f"{label}: {'성공 (' + str(os.path.getsize(path)) + ' bytes)' if path else '실패'}")
        if path:
            os.remove(path)
    photo = media_engine.unsplash_photo("city skyline at night")
    print("Unsplash 사진:", "성공 - " + photo["author"] if photo else "키 없음 또는 실패")
    print("\n=== 새 통계 자료로 만든 주제 후보 ===")
    for c in _kosis_candidates():
        print(f"{c['title_seed']} | 점수 {c['score']:.2f} | {c['topic_key']}")
    print("\n=== KOSIS 통계표 검색 (다음 연결 후보) ===")
    for word in ["월별 출생아수", "인구동향 월", "시도별 출생아수", "혼인건수", "외국인주민 현황"]:
        res = kosis_search(word)
        print(f"[{word}]", [(r.get("ORG_ID"), r.get("TBL_ID"), r.get("TBL_NM")) for r in res] or "결과 없음")


def _compare_lines(ticker):
    import yfinance as yf
    out = []
    for t, name, unit in _COMPARE.get(ticker, []):
        try:
            h = yf.Ticker(t).history(period="1y")["Close"].dropna()
            if len(h) < 30:
                continue
            last = float(h.iloc[-1])
            out.append(f"- {name}({t}): 최근가 {last:,.2f} {unit}, 1주 {(last / float(h.iloc[-6]) - 1) * 100:+.1f}%, "
                       f"한 달 {(last / float(h.iloc[-22]) - 1) * 100:+.1f}%, 1년 {(last / float(h.iloc[0]) - 1) * 100:+.1f}%\n"
                       f"  · {_price_stats(h)}")
        except Exception:
            continue
    return "\n".join(out) + "\n" if out else ""


def discover_energy():
    import yfinance as yf
    rows = []
    only = os.environ.get("TEST_TICKER", "")      # 시험용: 'energy:NG=F'처럼 종목을 정해 그 주제로 다시 쓰기(11-18 성적표: 천연가스 재시험)
    for t, name in _COMMODITIES.items():
        # 12-02 1140: 정한 종목만 받으면 같은 묶음(브렌트유↔WTI)이 빠져 자료가 얇아짐 → 같은 묶음은 받고, 주제 고르기만 정한 종목으로
        if only and t != only and (_COMMODITY_GROUP.get(only) is None or _COMMODITY_GROUP.get(t) != _COMMODITY_GROUP.get(only)):
            continue
        try:
            h = yf.Ticker(t).history(period="1y")["Close"].dropna()
            if len(h) < 30:
                continue
            last = float(h.iloc[-1])
            try:   # 차트 자료는 덤 - 만들다 실패해도 가격 자료는 그대로 쓴다
                weekly = h.iloc[::5].iloc[-52:]
                chart = {"labels": [f"{d.month}월" if i == 0 or d.month != weekly.index[i - 1].month else ""
                                    for i, d in enumerate(weekly.index)],
                         "values": [round(float(v), 2) for v in weekly]}
            except Exception:
                chart = {"labels": [], "values": []}
            try:
                stats = _price_stats(h)
            except Exception:
                stats = ""
            rows.append({"ticker": t, "name": name, "last": last, "chart": chart, "stats": stats,
                         "d1": (last / float(h.iloc[-2]) - 1) * 100, "w1": (last / float(h.iloc[-6]) - 1) * 100,
                         "m1": (last / float(h.iloc[-22]) - 1) * 100, "y1": (last / float(h.iloc[0]) - 1) * 100})
        except Exception:
            continue
    if not rows:
        return []
    # 주제 고르기·제목은 1주·1개월 변화로(2026-11-02). 하루 변화는 선물 만기 교체(롤오버)·시차 때문에 크게 튀는 일이 있어
    # (브렌트유 '하루 -10.5%'인데 같은 날 뉴스는 '-5.8%') 그것만으로 주제를 고르거나 제목을 달지 않는다.
    # 반복 금지 기간(21일) 안에 쓴 종목은 고르기 전에 뺀다(11-18: 가장 많이 움직인 종목을 이미 썼으면 choose_topic이 버려
    # 그날 에너지 후보가 0 - 신기술·바이오와 같은 문제). 시험에서 종목을 정했으면(TEST_TICKER) 그대로.
    recent = set() if only else _recent_keys("energy")
    fresh = [x for x in rows if f"energy:{x['ticker']}" not in recent and (not only or x["ticker"] == only)]
    if not fresh:
        return []
    best = max(fresh, key=lambda x: abs(x["m1"]) / 10 + abs(x["w1"]) / 5)
    strength = abs(best["m1"]) / 10 + abs(best["w1"]) / 5
    if strength < 0.6 and not only:
        return []
    group = [x for x in rows if _COMMODITY_GROUP.get(x["ticker"]) == _COMMODITY_GROUP.get(best["ticker"])]
    table = "\n".join(f"- {x['name']}({x['ticker']}): 최근가 {x['last']:,.2f} {_COMMODITY_UNIT.get(x['ticker'], '')}, "
                      f"1주 {x['w1']:+.1f}%, 한 달 {x['m1']:+.1f}%, 1년 {x['y1']:+.1f}%"
                      + (f"\n  · {x['stats']}" if x.get("stats") else "") for x in group)
    compare = _compare_lines(best["ticker"])
    news = google_news(f"{best['name']} 가격", 6)
    if abs(best["m1"]) >= abs(best["w1"]) or abs(best["m1"]) >= 3:
        move = f"한 달 새 {abs(best['m1']):.0f}% {'오른' if best['m1'] > 0 else '내린'}"
    else:
        move = f"일주일 새 {abs(best['w1']):.0f}% {'오른' if best['w1'] > 0 else '내린'}"
    # 11-10 사람 읽기(?p=334): '하루' 변화와 '제목·결론에 쓰지 말 것' 안내를 작가가 FAQ('하루 변화를 단정하지 않는 이유는?')로 만듦
    # (배운 원칙 10 - 자료의 안내문도 글감이 된다) → 하루 변화 숫자와 안내를 자료에서 아예 뺀다(주제 고르기에는 원래 안 씀).
    eia = _eia_weekly(_COMMODITY_GROUP.get(best['ticker'], ''))
    facts = (f"[사실 자료 - 원자재 선물 가격(가장 가까운 만기 계약), 야후 파이낸스 {datetime.now():%Y-%m-%d} 기준]\n{table}\n"
             + (f"\n[비교 가격 - 같은 기준일, 단위가 다르니 가격 수준을 직접 비교하지 말고 변화율만 비교]\n{compare}" if compare else "")
             + f"{eia}\n[관련 뉴스 - 제목만 확인됨(기사 본문은 확인 안 됨)]\n{_news_block(news)}\n")
    # 11-10 사람 읽기(?p=334): 재고만 있고 비교 가격이 없는데 제목이 '해외 가격으로 보기'를 약속 → 실제로 받은 자료만 제목에
    seen = ["1년 범위"] + (["재고"] if eia.strip() else []) + (["해외 가격"] if compare else [])
    return [{"category": "energy", "topic_key": f"energy:{best['ticker']}", "news": news, "search_seed": f"{best['name']} 가격",
             # 제목은 자료로 답할 수 있는 것만 약속한다(국내 기름값 자료가 없어 '생활에 미치는 영향'에 답을 못 했음, 2026-11-03)
             # '배경'·'전망'도 약속하지 않는다: 원인 자료가 없어 독자 가치 검토가 '제목 질문에 답 못함'으로 지적(2026-11-03 ?p=257)
             "title_seed": f"{best['name']} 가격 {move} 지금 위치: {'·'.join(seen)}{'으로' if seen[-1].endswith('가격') else '로'} 보기",
             "facts_text": facts, "score": 1.0 + min(strength - 0.6, 1.0),
             "reason": f"{best['name']} 한 달 {best['m1']:+.1f}%, 하루 {best['d1']:+.1f}%",
             "source_note": "원자재 가격: Yahoo Finance" + (", 재고: 미국 에너지정보청(EIA)" if os.environ.get("EIA_API_KEY") and _COMMODITY_GROUP.get(best["ticker"]) in _EIA_SERIES else "")
                            + _sources.check_line([_sources.ticker_link(best["ticker"]),
                                                   _sources.eia_link(_COMMODITY_GROUP.get(best["ticker"])) if os.environ.get("EIA_API_KEY") else ""]),
             "chart": {"title": f"{best['name']} 선물 가격 1년 흐름 (주간)", "unit": "", "kind": "line",
                       "source": f"Yahoo Finance ({best['ticker']})", **best["chart"]}}]


# 인구사회 자료는 한국 통계(KOSIS)라 외국 소식은 계기·관련 뉴스에서 뺀다(11-12 시험: '1인가구 통계' 검색에 '브라질 1인가구 1560만…
# [글로벌 1인가구]'가 섞여 주제 씨앗이 '브라질 1인 가구'가 됨 - 자료로 뒷받침 못 하는 외국 숫자가 작가에게 감).
# '세계'는 뺌: '한국 출산율 세계 최저'처럼 한국 이야기에 자주 붙음.
_FOREIGN = re.compile(r"글로벌|해외|브라질|미국|일본|중국|영국|프랑스|독일|이탈리아|스페인|캐나다|호주|인도|대만|베트남|러시아|유럽|북한|日|美|中")


def _domestic(news):
    return [n for n in news or [] if not _FOREIGN.search(n.get("title", ""))]


def discover_society():
    news = []
    for q in ["통계청 발표 인구", "국가데이터처 발표", "출생아 수 통계", "1인 가구 통계", "고령인구 비율 통계"]:
        news += google_news(q + " when:3d", 4)
    seen, uniq = set(), []
    for n in _domestic(news):
        if n["title"] not in seen:
            seen.add(n["title"])
            uniq.append(n)
    out = _kosis_candidates()
    if len(uniq) < 3:
        return out
    listing = "\n".join(f"{i}. {n['title']} ({n['source']})" for i, n in enumerate(uniq[:25]))
    pick = _ask_json(
        "아래 뉴스 중 '통계로 보는 사회' 글로 쓸 만한 공식 통계 발표 1개를 고르세요(인구·가구·출생·고령화·이주 등). "
        "정치적 논쟁이나 정책 찬반 기사, 여론조사는 피하세요. 마땅한 게 없으면 index를 -1로.\n"
        f"{listing}\n"
        'JSON으로만: {"index": 번호, "title_ko": "주제 한 줄", "keywords_ko": "같은 통계를 찾을 검색어", "why": "이유 한 문장"}') or {}
    try:
        idx = int(pick.get("index"))
        it = uniq[:25][idx] if idx >= 0 else None
    except (TypeError, ValueError, IndexError):
        it = None
    if not it:
        return out
    # 공식 통계(KOSIS) 표를 못 찾으면 이 뉴스로는 쓰지 않는다. 2026-11-08 성적표: 뉴스 제목만으로 쓴 인구사회 글은
    # 점수 1.0이어도 독자 가치 2/5·코드 계산 숫자 0개 - '가치 없는 콘텐츠'(뉴스 정리)에 가장 가까움.
    # 표는 실제 뉴스 제목으로만 고른다(11-18 시험: 뉴스 '초등 입학생 첫 30만 명 붕괴'인데 AI 요약 '저출생 심화에 따른…'의 '출생'이
    # 출생아 표를 불러와 제목-자료가 어긋남, 가치 0.4). 뉴스 제목에 맞는 표가 없으면 이 뉴스로는 안 쓴다(KOSIS 새 자료 후보는 그대로).
    tb = _kosis_table_for(it["title"])
    block, sm = kosis_fact_block(tb) if tb else ("", None)
    if not block:
        return out
    related = _domestic(google_news(pick.get("keywords_ko") or it["title"], 6))
    facts = block + "\n" + f"[사실 자료 - 관련 뉴스, 제목만 확인됨. 숫자는 제목에 나온 것만 쓰세요]\n{_news_block([it] + related)}\n"
    note = "국가통계포털(KOSIS) 공식 통계, 통계 발표 관련 보도(구글 뉴스)"
    chart = _kosis_chart(tb, sm)
    # 주제 이름은 뉴스 제목으로(11-18: AI 검색어로 만들었더니 같은 '초등 입학생' 뉴스가 세 번 다른 주제로 집계됨 - 반복 금지 검사도 못 막음)
    out.append({"category": "society", "topic_key": f"society:{_slug(it['title'])}",
                "search_seed": pick.get("keywords_ko") or "",
                "title_seed": pick.get("title_ko") or it["title"], "facts_text": facts, "news": [it] + related,
                "score": 1.1, "reason": pick.get("why", ""), "source_note": note, "chart": chart})
    return out


def _kosis_position(sm):
    """최근 값이 기간 중 최고/최저인지, 아니면 전년보다 늘었는지 줄었는지 - 제목에 쓸 짧은 사실."""
    vals = [v for _, v in (sm.get("series") or [])[-10:]]
    n = len(vals)
    if n >= 3 and vals[-1] == max(vals) and vals.count(vals[-1]) == 1:
        return f"최근 {n}년 중 가장 높음"
    if n >= 3 and vals[-1] == min(vals) and vals.count(vals[-1]) == 1:
        return f"최근 {n}년 중 가장 낮음"
    prev = sm.get("prev")
    if prev is None or sm["value"] == prev:
        return "전년과 같음"
    return "전년보다 늘어" if sm["value"] > prev else "전년보다 줄어"


def _kosis_candidates():
    """KOSIS에 아직 글로 안 쓴 새 기간 자료가 있으면 그 자체를 주제 후보로 (예: 2025년 출생아 수).
    같은 표·같은 기간은 한 번만 쓴다(기간이 바뀌어 새 자료가 나오면 다시 후보)."""
    if not _kosis_key():
        return []
    _, written = _category_history("society")
    cands = []
    for tb in KOSIS_TABLES:
        if tb.get("candidate") is False:
            continue
        block, sm = kosis_fact_block(tb)
        if not block or not sm:
            continue
        key = f"society:kosis:{tb['key']}:{sm['period']}"
        if key in written:
            continue
        period = _fmt_period(sm["period"], tb["prd"])
        # 제목용 이름: "출생아수(명)" → "출생아수" + 값 뒤에 "명", "고령인구비율 (A÷B×100)" → "고령인구비율"
        name, unit = sm["item"], sm["unit"]
        m = re.match(r"(.+?)\s*\(([^)]*)\)\s*$", name)
        if m:
            name = m.group(1)
            if not unit and m.group(2) in ("명", "건", "가구", "%"):
                unit = m.group(2)
        value = _fmt_val(sm["value"], unit)
        if sm["is_rate"]:
            move = abs(sm["value"] - (sm["prev"] or 0))
            strength = min(move / 2, 0.6)
        else:
            strength = min(abs(sm["rel"] or 0) / 10, 0.6)
        news = _domestic(google_news(f"{tb['name']} 통계", 5))
        facts = block + (f"\n[관련 뉴스 - 제목만 확인됨(기사 본문은 확인 안 됨)]\n{_news_block(news)}\n" if news else "")
        cands.append({"category": "society", "topic_key": key, "news": news, "chart": _kosis_chart(tb, sm), "search_seed": tb["name"],
                      # 어느 글에나 붙는 꼬리('숫자로 본 우리 사회의 변화') 대신 자료가 답하는 사실을 제목에(2026-11-03)
                      "title_seed": f"{period} {name} {value}, {_kosis_position(sm)}, 흐름과 의미 정리",
                      "facts_text": facts, "score": 1.2 + strength,
                      "reason": f"국가통계포털 {tb['name']} 새 자료 ({period} {name} {value})",
                      "source_note": f"국가통계포털(KOSIS) '{tb['name']}'" + _sources.check_line([_sources.kosis_link(tb["org"], tb["tbl"], tb["name"])])})
    cands.sort(key=lambda c: c["score"], reverse=True)
    return cands[:1]


ADAPTERS = {"trend": discover_trend, "tech": discover_tech, "bio": discover_bio,
            "energy": discover_energy, "society": discover_society}


# ============================================================
# 분야 고르기 + 아침 추천
# ============================================================

def _category_history(code):
    """그 분야 기록 파일에서 (마지막 글 날짜, 최근 topic_key 집합)."""
    path = f"{code}_article_state.json"
    state = _load_json_file(path, {"articles": []}) or {"articles": []}
    last, keys = None, {}
    for a in state.get("articles", []):
        try:
            dt = datetime.fromisoformat(a.get("timestamp", ""))
        except (ValueError, TypeError):
            continue
        last = dt if last is None or dt > last else last
        k = ((a.get("topic_data") or {}).get("_meta") or {}).get("topic_key")
        if k:
            keys[k] = max(keys.get(k, dt), dt)
    return last, keys


def choose_topic():
    now = datetime.now()
    scored = []
    for code, fn in ADAPTERS.items():
        try:
            cands = fn()
        except Exception as e:
            print(f"⚠️ [{code}] 발굴 실패(이 분야는 오늘 건너뜀): {type(e).__name__}: {e}")
            continue
        last, keys = _category_history(code)
        repeat_days = CATEGORIES[code]["repeat_days"]
        cands = [c for c in cands if c["topic_key"] not in keys or (now - keys[c["topic_key"]]).days >= repeat_days]
        if not cands:
            print(f"ℹ️ [{code}] 오늘 쓸 만한 새 소식 없음")
            continue
        best = max(cands, key=lambda c: c["score"])
        days_idle = (now - last).days if last else STALENESS_FULL_DAYS
        bonus = STALENESS_MAX_BONUS * min(days_idle, STALENESS_FULL_DAYS) / STALENESS_FULL_DAYS
        total = best["score"] + bonus + random.uniform(0, 0.3)
        print(f"   [{code}] 후보: {best['title_seed']} | 소식 {best['score']:.2f} + 공백 {bonus:.2f} → {total:.2f}")
        scored.append((total, best))
    if not scored:
        return None
    total, best = max(scored, key=lambda x: x[0])
    if total < MIN_PICK_SCORE:
        print(f"ℹ️ 가장 높은 후보도 기준({MIN_PICK_SCORE}) 미만이라 오늘은 건너뜁니다.")
        return None
    return best


def topic_label(c):
    return f"{CATEGORIES[c['category']]['label']} - {c['title_seed']}"


def run_discover_and_notify():
    pending = _load_json_file(PENDING_TOPIC_FILE, None)
    if pending and pending.get("taken"):   # 12-01: 회장이 지부에 맡긴 추천 → 새로 발굴
        pending = None
    if pending:
        age = (datetime.now() - datetime.fromisoformat(pending["created_at"])).days
        if age < REMINDER_MAX_DAYS:
            msg_id = _telegram_send_message(
                f"⏰ 아직 승인 안 하신 두 번째 글 추천이 있어요 ({age}일째)\n\n주제: {topic_label(pending)}\n이유: {pending['reason']}\n\n"
                "• 승인: [✅ 승인] 버튼 (누르면 10분 안에 '승인 확인' 답장이 와요)\n• 메모(선택): 이 메시지에 답장으로 '메모: 내용'",
                with_approve_button="approve_topic")
            pending["message_id"], pending["sent_at"] = msg_id, datetime.now().isoformat()
            if msg_id and msg_id is not True:
                pending["message_ids"] = (pending.get("message_ids") or []) + [msg_id]   # 첫 추천 + 리마인드 전부
            _save_json_file(PENDING_TOPIC_FILE, pending)
            return
        os.remove(PENDING_TOPIC_FILE)

    print("🔎 ETF 외 분야 발굴 중...")
    best = choose_topic()
    if not best:
        print("ℹ️ 오늘은 두 번째 글을 쉬어갑니다.")
        return
    msg_id = _telegram_send_message(
        f"📌 오늘의 두 번째 글 추천\n\n분야: {CATEGORIES[best['category']]['label']}\n주제: {best['title_seed']}\n"
        f"이유: {best['reason']}\n\n• 승인: [✅ 승인] 버튼 (누르면 10분 안에 '승인 확인' 답장이 와요)\n• 메모(선택): 이 메시지에 답장으로 '메모: 내용'\n"
        f"({REMINDER_MAX_DAYS}일간 리마인드되고, 응답 없으면 새로 추천해드려요)",
        with_approve_button="approve_topic")
    if not msg_id:
        # 못 보낸 추천을 저장하면 다음 날 '아직 승인 안 하신…'으로 엉뚱하게 리마인드되므로 버린다.
        print("❌ 텔레그램 전송에 실패해 추천을 저장하지 않았습니다. TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID를 확인하세요.")
        return
    best.update({"created_at": datetime.now().isoformat(), "sent_at": datetime.now().isoformat(), "message_id": msg_id,
                 "message_ids": [msg_id] if msg_id is not True else []})
    _save_json_file(PENDING_TOPIC_FILE, best)
    print(f"✅ 두 번째 글 추천을 보냈습니다: {topic_label(best)}")


# ============================================================
# 발행 (승인 후, BLOG_CATEGORY=<분야>로 실행)
# ============================================================

def run_confirmed():
    ctx = _load_json_file(CONFIRMED_TOPIC_FILE, None)
    if not ctx:
        print("ℹ️ 승인된 두 번째 글이 없습니다.")
        return
    os.remove(CONFIRMED_TOPIC_FILE)
    cfg = CATEGORIES[ctx["category"]]
    produce_article(
        kind_label=cfg["kind"], title_seed=ctx["title_seed"], facts_text=ctx["facts_text"], rules=cfg["rules"],
        category_label=cfg["label"], article_type=ctx["category"], topic_id=ctx["topic_key"],
        memo=(ctx.get("memo") or "").strip(),
        closing_html=closing_block(ctx.get("source_note", ""), ctx.get("news", []),
                                   "<br/>건강·치료에 관한 결정은 반드시 의료진과 상의하세요." if ctx["category"] == "bio" else ""),
        meta={"topic_key": ctx["topic_key"]},
        chart=ctx.get("chart"), search_seed=ctx.get("search_seed", ""),
    )


def run_test(category):
    """시험용: 승인 없이 그 분야 후보 중 가장 강한 것으로 바로 글을 쓴다(공개 안 됨 - 자동 발행이 꺼져 있으면 임시글).
    두 번째 글(에너지·사회 등)을 텔레그램 승인을 기다리지 않고 시험하려고 만들었다(2026-11-02)."""
    pend = _load_json_file(PENDING_TOPIC_FILE, {}) or {}
    if ":" in category and pend.get("topic_key") == category and pend.get("facts_text"):
        # 12-02 낮 추천(예 trend:임금피크제)을 그대로 쓰기 - 'trend'만 넣으면 오늘 검색어를 새로 골라 다른 주제가 됨
        print(f"🧪 시험 글(낮 추천 그대로): {pend.get('title_seed', '')}")
        _save_json_file(CONFIRMED_TOPIC_FILE, dict(pend, memo=""))
        run_confirmed()
        return
    category, _, ticker = category.partition(":")
    if ticker:
        os.environ["TEST_TICKER"] = ticker
    if category not in ADAPTERS:
        print(f"❌ 알 수 없는 분야: {category} (가능: {', '.join(ADAPTERS)})")
        return
    cands = [c for c in (ADAPTERS[category]() or []) if c.get("facts_text")]
    if not cands:
        print(f"ℹ️ {category} 분야에 지금 쓸 만한 후보가 없습니다.")
        return
    best = max(cands, key=lambda c: c.get("score", 0))
    print(f"🧪 시험 글: [{category}] {best['title_seed']} (소식 강도 {best.get('score', 0):.2f})")
    _save_json_file(CONFIRMED_TOPIC_FILE, dict(best, category=category, memo=""))
    run_confirmed()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", metavar="분야", help="시험 글 1편(승인 없이, 임시글): trend/tech/bio/energy/society")
    ap.add_argument("--discover", action="store_true")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--check-sources", action="store_true", help="EIA·KOSIS 키와 통계표 점검 (발행 안 함)")
    ap.add_argument("--if-due", action="store_true", help="오늘 추천을 아직 안 보냈고 12:07(KST)이 지났을 때만")
    args = ap.parse_args()
    if args.test:
        run_test(args.test)
    elif args.check_sources:
        run_check_sources()
    elif args.discover:
        if args.if_due and not _discover_due("topic", 12, 7):
            print("ℹ️ 오늘 두 번째 글 추천은 이미 보냈거나 아직 시간이 안 됐습니다.")
        else:
            _mark_discovered("topic")
            run_discover_and_notify()
    elif args.run:
        run_confirmed()
