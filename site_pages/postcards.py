"""소개 페이지 '모은 그림'(COLLECTION) 엽서 - T6(12-01 사용자 확인: 소개 B안 + 나라별 엽서).
나라마다 '그 나라 그림이 표지에 들어간 가장 최근 공개 글' 하나를 엽서로. 표지 그림 칸만 잘라 보이고, 누르면 그 글로.
  - 나라 판정: 표지 배정(lab/art/pool/assigned.json)의 그림 폴더 나라 == 글 나라(cover.country_for). 다른 나라 그림을
    빌려 쓴 글(그 나라 그림이 없을 때)은 넣지 않는다 - '그 나라 그림을 모은다'는 말과 맞게.
  - 영어 소개: 그 글의 영어판이 공개돼 있으면 영어판 표지·주소로(없으면 그 나라는 빠짐).
  - upload.refresh_slug가 about-ondo / about-ondo-en을 갱신할 때 <div ... id="o-postcards"></div> 자리를 채운다.
그림은 <img>로 넣는다(워드프레스가 style 속성을 지울 수 있음) - 자르기는 theme/ondo.css .o-pcard i img."""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
NAMES = {"korea": ("KOREA", "한국", "Korea"), "usa": ("USA", "미국", "United States"), "japan": ("JAPAN", "일본", "Japan"),
         "france": ("FRANCE", "프랑스", "France"), "china": ("CHINA", "중국", "China"), "india": ("INDIA", "인도", "India"),
         "uk": ("UK", "영국", "United Kingdom"), "germany": ("GERMANY", "독일", "Germany"), "taiwan": ("TAIWAN", "대만", "Taiwan")}
SLOT = re.compile(r'<div class="o-postcards" id="o-postcards">.*?</div><!-- /o-postcards -->|<div class="o-postcards" id="o-postcards"></div>', re.S)


def pick(posts, assigned):
    """posts: 최근 순 [{ID,title,URL,featured_image,cat}] → 나라 순서대로 [(나라, 글)] (나라마다 가장 최근 하나)."""
    from ondo.media.cover import country_for
    seen = {}
    for p in posts:
        art = assigned.get(p["title"]) or ""
        c = art.split("/")[0]
        if c and c in NAMES and c not in seen and p.get("featured_image") and c == country_for(p["title"], category=p.get("cat") or "etf"):
            seen[c] = p
    return [(c, seen[c]) for c in NAMES if c in seen]


def html(cards, en=False):
    """cards: [(나라, {URL, featured_image})] → 엽서 칸 HTML(마지막은 '다음 나라' 빈 칸)."""
    n = len(cards)
    head = f"{n} countries so far" if en else f"지금까지 {n}개 나라"
    out = [f'<div class="o-postcards" id="o-postcards"><p class="o-pc-head"><span>COLLECTION</span><b>{head}</b></p><div class="o-pc-row">']
    for c, p in cards:
        tag, ko, eng = NAMES[c]
        sub = f"Latest post with a painting from {eng}" if en else f"{ko} 그림이 들어간 최근 글"
        out.append(f'<a class="o-pcard" href="{p["URL"]}"><i><img src="{p["featured_image"]}" alt="" loading="lazy" /></i>'
                   f'<span class="o-pc-name">{tag}</span><small>{sub}</small></a>')
    out.append('<span class="o-pcard is-next" aria-hidden="true"><i></i><span class="o-pc-name">NEXT ?</span><small>&nbsp;</small></span>')
    out.append('</div></div><!-- /o-postcards -->')
    return "".join(out)


def fill(page_html, cards, en=False):
    return SLOT.sub(lambda m: html(cards, en), page_html, count=1)


def _wp_posts(s, h, base, n=60):
    r = s.get(base, headers=h, params={"status": "publish", "number": n, "order_by": "date",
                                       "fields": "ID,title,URL,featured_image,slug,categories"}, timeout=30)
    out = []
    for p in (r.json() or {}).get("posts", []) if r.ok else []:
        cats = list((p.get("categories") or {}).values())
        out.append({"ID": p["ID"], "title": re.sub(r"&#8217;|&#039;", "'", p.get("title") or ""), "URL": p.get("URL"),
                    "slug": p.get("slug"), "featured_image": p.get("featured_image"), "cat": (cats[0].get("slug") if cats else "etf")})
    return out


def cards_for(en=False, session=None):
    """워드프레스에서 최근 공개 글을 받아 엽서 목록. 영어면 그 글의 영어판(lab/translate/<번호>.en.html의 주소)으로 바꿈."""
    import requests
    import blog_engine as be
    s = session or requests
    h = {"Authorization": f"Bearer {be.WP_OAUTH_TOKEN}"}
    base = f"https://public-api.wordpress.com/rest/v1.1/sites/{be.WP_SITE_ID}/posts/"
    assigned = json.load(open(os.path.join(ROOT, "lab", "art", "pool", "assigned.json"), encoding="utf-8"))
    posts = _wp_posts(s, h, base)
    if not en:
        return pick(posts, assigned)
    by_slug = {p["slug"]: p for p in posts}
    from site_pages.translate import load_en

    def en_of(p):
        """그 글의 영어판(공개된 것만) → {URL, featured_image, title} 또는 None."""
        try:
            slug = load_en(p["ID"])["slug"]
        except Exception:
            return None
        e = by_slug.get(slug)
        if not e:
            r = s.get(base + "slug:" + slug, headers=h, params={"fields": "status,URL,featured_image"}, timeout=20)
            e = r.json() if r.ok and (r.json() or {}).get("status") == "publish" else None
        return e if e and e.get("featured_image") else None
    # 12-01: 나라의 가장 최근 글에 영어판이 아직 없으면 그 나라가 통째로 빠졌음(영어 엽서 0장) → 영어판 있는 글 중에서 고름
    ko_with_en = []
    for p in posts:
        e = en_of(p)
        if e:
            ko_with_en.append({**p, "URL": e["URL"], "featured_image": e["featured_image"]})
    return pick(ko_with_en, assigned)
