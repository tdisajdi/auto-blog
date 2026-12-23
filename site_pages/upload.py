"""사이트 기본 페이지(소개·개인정보처리방침·문의·면책 안내)를 워드프레스 '페이지'로 올린다(2026-11-11 사용자 결정).
- 글(post)이 아니라 페이지(page)라 카테고리에 안 들어간다.
- 같은 주소(slug)의 페이지가 있으면 새로 만들지 않고 내용만 바꾼다(여러 번 돌려도 하나).
- 기본은 비공개 초안(draft). 공개(publish)는 사용자가 초안을 보고 "공개해"라고 한 뒤에만 - 깃허브 입력 site_pages=publish.
파일 첫 줄: <!-- slug: about | title: ondo 소개 --> 처럼 주소와 제목을 적는다. <!-- 운영자 확인 필요 ... --> 주석은 올리기 전에 뺀다."""
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.dirname(os.path.abspath(__file__))
_HEAD = re.compile(r"^\s*<!--\s*slug:\s*([\w-]+)\s*\|\s*title:\s*(.+?)\s*-->\s*", re.S)


def load_pages(include_en=False):
    out = []
    paths = sorted(glob.glob(os.path.join(HERE, "*.html")))
    if include_en:  # 11-20 영어 소개 본문 갱신용 - 전체 올리기(main)는 예전처럼 한국어만(영어는 pll_plugin이 연결)
        paths += sorted(glob.glob(os.path.join(HERE, "en", "*.html")))
    for p in paths:
        s = open(p, encoding="utf-8").read()
        m = _HEAD.match(s)
        if not m:
            continue
        body = re.sub(r"<!--.*?-->\s*", "", s[m.end():], flags=re.S).strip()
        # 12-08 사용자: 문의 양식 받는 주소를 운영용 메일로 - 저장소가 공개라 주소는 시크릿(SEC_CONTACT_EMAIL)에서, 없으면 사이트 기본(관리자 메일)
        mail = (os.environ.get("SEC_CONTACT_EMAIL") or "").strip()
        body = body.replace(' to="{{CONTACT_EMAIL}}"', f' to="{mail}"' if mail else "")
        out.append({"slug": m.group(1), "title": m.group(2), "html": body})
    return out


def refresh_page(page, session=None):
    """이미 있는 페이지의 본문만 새로 바꾼다(공개 여부·제목·주소는 그대로). 없으면 아무것도 안 함.
    온도판(ondo-board) 매일 숫자 갱신 전용(11-12) - 공개 페이지라도 본문 숫자만 바뀜. retitle이 있으면 제목도(12-23 비교표)."""
    if _amp_in_script(page.get("html")):
        return False, f"{page['slug']}: 스크립트에 & 글자 - 워드프레스가 &#038;로 바꿔 깨짐(12-11 연표)"
    import requests
    import blog_engine as be
    s = session or requests
    h = {"Authorization": f"Bearer {be.WP_OAUTH_TOKEN}"}
    base = f"https://public-api.wordpress.com/rest/v1.1/sites/{be.WP_SITE_ID}/posts/"
    r = s.get(base + "slug:" + page["slug"], headers=h, params={"fields": "ID,status,URL,type"}, timeout=20)
    if r.status_code != 200 or (r.json() or {}).get("type") != "page":
        return False, f"{page['slug']}: 페이지가 없어 갱신 안 함"
    j = r.json()
    r2 = s.post(base + str(j["ID"]), headers=h, data={"content": page["html"], **({"excerpt": page["excerpt"]} if page.get("excerpt") else {}),
                                                        **({"title": page["title"]} if page.get("retitle") else {})}, timeout=60)
    if r2.status_code != 200:
        return False, f"{page['slug']}: 갱신 실패 {r2.status_code} {r2.text[:160]}"
    after = (r2.json() or {}).get("status")
    return after == j.get("status"), f"{page['slug']}: 숫자 갱신 - {after} (번호 {j['ID']})"


def _amp_in_script(h):
    """12-11 워드프레스가 본문 <script>의 &를 &#038;로 바꿔 연표 그래프가 깨짐 → 실행되는 스크립트에 & 글자가 있으면 올리지 않음
    (text/plain·application/json은 실행기가 되돌리므로 뺌)."""
    import re
    return [m.group(2)[:60] for m in re.finditer(r'<script(\s[^>]*)?>(.*?)</script>', h or "", re.S)
            if "&" in m.group(2) and not re.search(r'type="(text/plain|application/json)"', m.group(1) or "")]


def upsert_page(page, status, session=None):
    bad = _amp_in_script(page.get("html"))
    if bad:
        return False, f"{page['slug']}: 스크립트에 & 글자 - 워드프레스가 &#038;로 바꿔 깨짐(12-11 연표). text/plain + 실행기로: {bad[0]!r}"
    import requests
    import blog_engine as be
    s = session or requests
    h = {"Authorization": f"Bearer {be.WP_OAUTH_TOKEN}"}
    base = f"https://public-api.wordpress.com/rest/v1.1/sites/{be.WP_SITE_ID}/posts/"
    r = s.get(base + "slug:" + page["slug"], headers=h, params={"fields": "ID,status,URL,type"}, timeout=20)
    data = {"title": page["title"], "content": page["html"], "type": "page", "status": status, "slug": page["slug"],
            "comment_status": "closed"}
    if r.status_code == 200 and (r.json() or {}).get("type") == "page" and (r.json() or {}).get("status") == "publish":
        # 2026-11-11 사고: 기존 공개 'About'(번호 1)을 초안으로 덮고 비공개로 바꿈 → 이미 공개된 페이지는 절대 건드리지 않는다
        return False, f"{page['slug']}: 같은 주소의 공개 페이지가 이미 있어 건드리지 않음({r.json().get('URL')}) - 사용자에게 물을 것"
    if r.status_code == 200 and (r.json() or {}).get("type") == "page":
        pid = r.json()["ID"]
        r2 = s.post(base + str(pid), headers=h, data=data, timeout=60)
        verb = "바꿈"
    else:
        r2 = s.post(base + "new/", headers=h, data=data, timeout=60)
        verb = "새로 만듦"
    if r2.status_code not in (200, 201):
        return False, f"{page['slug']}: 실패 {r2.status_code} {r2.text[:160]}"
    j = r2.json()
    return True, f"{page['slug']}: {verb} - {j.get('status')} {j.get('URL', '')} (번호 {j.get('ID')})"


def main(status="draft"):
    if status not in ("draft", "publish"):
        print("status는 draft 또는 publish")
        return 1
    import blog_engine as be
    if not (be.WP_OAUTH_TOKEN and be.WP_SITE_ID):
        print("WP_OAUTH_TOKEN/WP_SITE_ID 없음")
        return 1
    ok_all = True
    for p in load_pages():
        ok, msg = upsert_page(p, status)
        ok_all &= ok
        print(("✅ " if ok else "❌ ") + msg)
    return 0 if ok_all else 1


def refresh_slug(slug):
    """이미 공개된 기본 페이지 하나의 본문만 저장소 파일 내용으로 바꾼다(공개 상태·제목·주소 그대로). 11-19 개인정보처리방침 한 줄 추가용."""
    for p in load_pages(include_en=True):
        if p["slug"] == slug:
            if 'id="o-postcards"' in p["html"]:      # 12-01 T6: 소개 페이지 엽서를 공개 글에서 채움
                from site_pages import postcards
                cards = postcards.cards_for(en=slug.endswith("-en"))
                p["html"] = postcards.fill(p["html"], cards, en=slug.endswith("-en"))
                print(f"엽서 {len(cards)}장: {', '.join(c for c, _ in cards)}")
            ok, msg = refresh_page(p)
            print(("✅ " if ok else "❌ ") + msg)
            return 0 if ok else 1
    print("저장소에 그 주소의 페이지 파일이 없음:", slug)
    return 1


def hide_pages(slugs):
    """12-03 사용자 '빈 분야 페이지 비공개로': 페이지를 초안으로(지우지 않음 - 첫 글이 생기면 다시 publish). hide:society,energy"""
    import requests
    import blog_engine as be
    h = {"Authorization": f"Bearer {be.WP_OAUTH_TOKEN}"}
    base = f"https://public-api.wordpress.com/rest/v1.1/sites/{be.WP_SITE_ID}/posts/"
    bad = 0
    for slug in [x for x in slugs.split(",") if x]:
        r = requests.get(base + "slug:" + slug, headers=h, params={"fields": "ID,status,type"}, timeout=20)
        j = r.json() if r.status_code == 200 else {}
        if j.get("type") != "page":
            print(f"❌ {slug}: 페이지 아님/없음"); bad += 1; continue
        r2 = requests.post(base + str(j["ID"]), headers=h, data={"status": "draft"}, timeout=60)
        st = (r2.json() or {}).get("status") if r2.status_code == 200 else r2.status_code
        print(("✅ " if st == "draft" else "❌ ") + f"{slug}: {j.get('status')} → {st}")
        bad += st != "draft"
    return 1 if bad else 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] in ("data-hub-draft", "data-hub-publish", "data-hub-refresh"):   # 12-12 데이터 모음 페이지(머리글 '데이터' 탭)
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import data_hub
        sys.exit(data_hub.main(sys.argv[1][9:]))
    if len(sys.argv) > 1 and sys.argv[1] in ("heat-draft", "heat-refresh", "heat-publish", "heat-check"):   # 12-12 시장 체온계 페이지(publish는 사용자 확인 후만)
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        from ondo import heat_page
        sys.exit(heat_page.main(sys.argv[1][5:]))
    if len(sys.argv) > 1 and sys.argv[1] == "seo-probe":     # 12-12 구글 노출 진단
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import seo_probe
        sys.exit(seo_probe.main())
    if len(sys.argv) > 1 and sys.argv[1] == "gsc":     # 수동 실행 site_pages=gsc(워크플로 글자 한도 때문에 여기로)
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import gsc
        sys.exit(gsc.main())
    if len(sys.argv) > 1 and sys.argv[1].split(":")[0] == "qa":     # 주간 QA(qa / qa:ox) - 12-03
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import qa_review
        sys.exit(qa_review.run("ox" if sys.argv[1] == "qa:ox" else "audit"))
    if len(sys.argv) > 1 and sys.argv[1].startswith("t8-timeline"):     # 12-11 T8 연표(t8-timeline / -draft / -publish), 워크플로 글자 한도
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        from site_pages import t8_timeline
        sys.exit(t8_timeline.main(sys.argv[1][12:] or "preview"))
    if len(sys.argv) > 1 and sys.argv[1].startswith("twin-table"):     # 12-11 같은 지수 ETF 비교표(twin-table / -draft / -publish)
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        from site_pages import twin_table
        sys.exit(twin_table.main(sys.argv[1][11:] or "preview"))
    if len(sys.argv) > 1 and sys.argv[1] in ("boll-test", "boll-fan", "boll-fandata", "heat"):         # 12-12 기준을 합친 볼린저가 더 맞나 확인(과거 자료)
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        from site_pages import boll_test
        a = sys.argv[1]
        sys.exit(boll_test.main_fan() if a == "boll-fan" else boll_test.main_fandata() if a == "boll-fandata" else boll_test.main_heat() if a == "heat" else boll_test.main())
    if len(sys.argv) > 1 and sys.argv[1] == "source-health":      # 12-12 자료원 건강 점검을 손으로 한 번(매일 아침 것과 같음)
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        from ondo.checks import source_health
        sys.exit(source_health.main())
    if len(sys.argv) > 1 and sys.argv[1].split(":")[0] in ("ochart", "ochart-check"):     # 12-12 공개 글 Plotly → 자체 그래프
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        from site_pages import ochart_migrate
        sys.exit(ochart_migrate.main(sys.argv[1].split(":", 1)[1], apply=sys.argv[1].startswith("ochart:")))
    if len(sys.argv) > 1 and sys.argv[1] == "probe-ext":     # 12-12 외부 의존 점검(크롬 긁기 vs 크롬 없이)
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import probe_ext
        sys.exit(probe_ext.main())
    if len(sys.argv) > 1 and sys.argv[1].startswith("boll"):     # 12-11 온도판 볼린저밴드 칸 시안(boll)
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        from ondo import boll
        sys.exit(boll.main(sys.argv[1][5:] or "preview"))
    if len(sys.argv) > 1 and sys.argv[1].startswith("hide:"):
        sys.exit(hide_pages(sys.argv[1][5:]))
    if len(sys.argv) > 2 and sys.argv[1] == "refresh":
        sys.exit(refresh_slug(sys.argv[2]))
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "draft"))
