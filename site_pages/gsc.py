"""구글 서치콘솔 주간 자동 작업(12-03 사용자 '매번 내가 해야 해? 자동으로 못 해?').

  python site_pages/gsc.py      사이트맵 다시 제출 + 공개 글마다 색인 여부 확인 → lab/gsc_status.json

왜: 구글이 사이트맵을 11-18 뒤로 안 읽어 공개 글 32편을 몰랐다(아는 주소 14·색인 2). 예전 '주소만 알려 주는 알림'은
2023년에 없어져, 공식 Search Console API로 매주 다시 제출하는 것이 자동으로 할 수 있는 길이다.
'색인 생성 요청' 버튼은 일반 글용 API가 없다(Indexing API는 구인·생방송 전용 - 블로그 글에 쓰면 지침 위반, 쓰지 않음).
필요한 것: 깃허브 시크릿 GSC_SERVICE_ACCOUNT_JSON(서비스 계정 키, 서치콘솔 '사용자 및 권한'에 그 이메일 추가). 없으면 조용히 건너뜀.
"""
import json
import os
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.environ.get("GSC_SITE_URL") or "https://ondo99.com/"
# 12-30: 사이트맵은 매일 읽히는데 공개 주소 84개 중 67개를 '모름' - 구글 안내(2014-10 공식 블로그)대로 RSS도 같이 낸다(새 글·바뀐 글 알림용)
SITEMAPS = ["sitemap_index.xml", "post-sitemap.xml", "feed/", "en/feed/"]


def _service():
    raw = os.environ.get("GSC_SERVICE_ACCOUNT_JSON", "")
    if not raw:
        return None
    from google.oauth2 import service_account
    from googleapiclient.discovery import build
    cred = service_account.Credentials.from_service_account_info(
        json.loads(raw), scopes=["https://www.googleapis.com/auth/webmasters"])
    return build("searchconsole", "v1", credentials=cred, cache_discovery=False)


def _published_links():
    import requests
    out, page = [], 1
    while True:
        r = requests.get("https://ondo99.com/wp-json/wp/v2/posts",
                         params={"per_page": 100, "page": page, "_fields": "id,link"}, timeout=60)
        if r.status_code != 200 or not r.json():
            break
        out += r.json()
        if len(r.json()) < 100:
            break
        page += 1
    return out


def main():
    svc = _service()
    if svc is None:
        print("ℹ️ GSC_SERVICE_ACCOUNT_JSON 없음 - 서치콘솔 자동 작업 건너뜀")
        return 0
    bad = 0
    for sm in SITEMAPS:
        try:
            svc.sitemaps().submit(siteUrl=SITE, feedpath=SITE + sm).execute()
            print(f"✅ 사이트맵 다시 제출: {sm}")
        except Exception as e:
            print(f"❌ 사이트맵 제출 실패 {sm}: {type(e).__name__}: {str(e)[:200]}")
            bad += 1
    status = {}
    for p in _published_links():
        try:
            r = svc.urlInspection().index().inspect(body={"inspectionUrl": p["link"], "siteUrl": SITE}).execute()
            ir = r.get("inspectionResult", {}).get("indexStatusResult", {})
            status[str(p["id"])] = {"url": p["link"], "verdict": ir.get("verdict"), "state": ir.get("coverageState"),
                                    "last_crawl": ir.get("lastCrawlTime"),
                                    "fetch": ir.get("pageFetchState"), "robots": ir.get("robotsTxtState")}
        except Exception as e:
            status[str(p["id"])] = {"url": p["link"], "error": f"{type(e).__name__}: {str(e)[:120]}"}
    n_ok = sum(1 for v in status.values() if v.get("verdict") == "PASS")
    sms = {}      # 12-08 구글이 사이트맵을 실제로 읽었는지(내려받은 날·글 수·오류) - 'URL을 모름'이 많을 때 원인 가리기
    try:
        for e in svc.sitemaps().list(siteUrl=SITE).execute().get("sitemap", []):
            sms[e.get("path", "").replace(SITE, "")] = {
                "downloaded": e.get("lastDownloaded"), "pending": e.get("isPending"),
                "errors": e.get("errors"), "warnings": e.get("warnings"),
                "urls": sum(int(c.get("submitted", 0)) for c in e.get("contents", []))}
        for k, v in sms.items():
            print(f"[gsc] 사이트맵 {k}: 내려받음 {v['downloaded']} 대기 {v['pending']} 주소 {v['urls']} 오류 {v['errors']}")
    except Exception as e:
        print(f"⚠️ 사이트맵 상태 읽기 실패: {type(e).__name__}: {str(e)[:150]}")
    out = {"checked": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "indexed": n_ok, "total": len(status),
           "sitemaps": sms, "posts": status}
    json.dump(out, open(os.path.join(ROOT, "lab", "gsc_status.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"[gsc] 공개 글 {len(status)}편 중 색인 {n_ok}편")
    blocked = {k: v for k, v in status.items() if v.get("fetch") not in (None, "SUCCESSFUL", "PAGE_FETCH_STATE_UNSPECIFIED")}
    if blocked:      # 403·robots 차단처럼 구글이 글을 못 가져간 경우는 실패로 띄움(기다려도 안 풀림)
        print(f"❌ 구글이 가져가지 못한 글 {len(blocked)}편: " + ", ".join(f"{k}({v['fetch']})" for k, v in blocked.items()))
        bad += 1
    for k, v in status.items():
        if v.get("verdict") != "PASS":
            print(f"  - {k} {v.get('state') or v.get('error')}")
    return 1 if bad else 0


def inspect_all():
    """12-17 사용자 '목록 다 색인 요청했는데 안 됐잖아': 글·페이지마다 구글 판정을 자세히(구글이 고른 대표 주소, 마지막 크롤링,
    크롤러 종류, 색인 허용 상태, 사이트맵·참조 주소) - '왜 안 넣나'를 추측이 아니라 판정으로 본다. site_pages=gsc:all"""
    import requests
    svc = _service()
    if svc is None:
        print("GSC 키 없음")
        return 1
    links = [p["link"] for p in _published_links()]
    for kind in ("pages",):
        r = requests.get(f"https://ondo99.com/wp-json/wp/v2/{kind}", params={"per_page": 100, "_fields": "link"}, timeout=60)
        links += [x["link"] for x in (r.json() if r.status_code == 200 else [])]
    links.append(SITE)
    seen = {}
    for u in dict.fromkeys(links):
        try:
            ir = svc.urlInspection().index().inspect(body={"inspectionUrl": u, "siteUrl": SITE}).execute()["inspectionResult"]["indexStatusResult"]
        except Exception as e:
            print(f"- {u} 오류 {type(e).__name__}: {str(e)[:100]}")
            continue
        st = ir.get("coverageState")
        seen[st] = seen.get(st, 0) + 1
        gc, uc = ir.get("googleCanonical"), ir.get("userCanonical")
        print(f"- {u}\n    {st} | 크롤 {ir.get('lastCrawlTime')} {ir.get('crawledAs')} | 가져옴 {ir.get('pageFetchState')} | 색인허용 {ir.get('indexingState')}"
              f" | 대표주소 {'같음' if gc in (None, uc) else '다름: 구글=' + str(gc) + ' 우리=' + str(uc)}"
              f" | 사이트맵 {len(ir.get('sitemap') or [])} 참조 {len(ir.get('referringUrls') or [])}")
    print("\n[요약] " + ", ".join(f"{k} {v}" for k, v in sorted(seen.items(), key=lambda x: -x[1])))
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "all":
        sys.exit(inspect_all())
    sys.exit(main())
