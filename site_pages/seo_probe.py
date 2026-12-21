"""12-12 구글 노출 진단(사용자 '노출이 아무 관련 없는 do99 2건뿐'). python site_pages/upload.py seo-probe
① 서치콘솔 검색 실적(검색어·페이지, 최근 90일) ② 주요 화면 URL 검사(구글이 아는지·마지막 크롤·막힘)
③ 깃허브 서버에서 화면을 직접 받아 구글이 보는 머리말(robots·canonical·제목·설명·hreflang·구조화 자료) 확인."""
import os
import re
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
PAGES = ["https://ondo99.com/2026/11/20/mdd-etf-guide/", "https://ondo99.com/2026/12/06/india-etf-usd-krw-returns/", "https://ondo99.com/category/etf/", "https://ondo99.com/", "https://ondo99.com/about-ondo/", "https://ondo99.com/ondo-board/",
         "https://ondo99.com/2026/12/11/" , "https://ondo99.com/market-events-timeline/", "https://ondo99.com/en/",
         "https://ondo99.com/sitemap_index.xml", "https://ondo99.com/post-sitemap.xml"]
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"}


def head_info(url):
    import requests
    try:
        r = requests.get(url, headers=UA, timeout=40, allow_redirects=True)
    except Exception as e:
        return f"{url} 못 받음 {type(e).__name__}"
    h = r.text

    def g(p):
        m = re.search(p, h, re.I | re.S)
        return m.group(1).strip()[:150] if m else "-"
    v = {"robots": g(r"<meta[^>]+name=.robots.[^>]+content=.([^\"']+)"), "canon": g(r"<link[^>]+rel=.canonical.[^>]+href=.([^\"']+)"),
         "title": g(r"<title[^>]*>(.*?)</title>"), "desc": g(r"<meta[^>]+name=.description.[^>]+content=.([^\"]+)"),
         "og": g(r"<meta[^>]+property=.og:title.[^>]+content=.([^\"]+)"), "h1": g(r"<h1[^>]*>(.*?)</h1>")[:80],
         "hl": len(re.findall("hreflang", h)), "ld": len(re.findall(r"application/ld\+json", h)),
         "posts": len(set(re.findall(r'href="(https://ondo99\.com/(?:en/)?20\d\d/\d\d/\d\d/[^"#?]+)', h))),
         "nofollow": len(re.findall(r'rel="[^"]*nofollow', h)), "noscript": len(re.findall("<noscript", h)),
         "loc": len(re.findall("<loc>", h)), "loc1": g(r"<loc>(.*?)</loc>"), "xr": r.headers.get("x-robots-tag", "-")}
    return (f"{url}\n   상태 {r.status_code} 최종 {r.url} X-Robots {v['xr']} 길이 {len(h)}\n"
            f"   robots {v['robots']} | canonical {v['canon']}\n   title {v['title']}\n   desc {v['desc']}\n"
            f"   og:title {v['og']} | hreflang {v['hl']}개 | JSON-LD {v['ld']}개 | h1 {v['h1']}\n"
            f"   loc 수 {v['loc']} 첫 loc {v['loc1']} | 글 링크(서로 다른 주소) {v['posts']}개 | nofollow {v['nofollow']}")


BOTS = {"Googlebot": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
        "Googlebot폰": "Mozilla/5.0 (Linux; Android 6.0.1; Nexus 5X Build/MMB29P) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Mobile Safari/537.36 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
        "AdsBot": "AdsBot-Google (+http://www.google.com/adsbot.html)", "Mediapartners": "Mediapartners-Google",
        "Chrome": UA["User-Agent"], "기본": "python-requests"}


def ua_check():
    """12-21 색인 0 진단: 이 작업 환경에서 Googlebot 이름이 403 - 사이트가 막는지 깃허브에서 다시 잰다."""
    import requests
    print("\n== 봇 이름별 응답(사이트가 구글 봇을 막는지) ==")
    for u in (PAGES[0], "https://ondo99.com/", "https://ondo99.com/robots.txt", "https://ondo99.com/post-sitemap.xml"):
        for k, ua in BOTS.items():
            try:
                r = requests.get(u, headers={"User-Agent": ua}, timeout=40)
                print(f"  {k:12s} {r.status_code} 길이 {len(r.text)} 서버 {r.headers.get('server', '-')} {u}")
            except Exception as e:
                print(f"  {k:12s} 못 받음 {type(e).__name__} {u}")


def main():
    ua_check()
    import gsc
    svc = gsc._service()
    if svc:
        end = date.today()
        for dims in (["query"], ["page"], ["query", "page"], ["country"], ["device"]):
            try:
                r = svc.searchanalytics().query(siteUrl=gsc.SITE, body={
                    "startDate": str(end - timedelta(days=90)), "endDate": str(end), "dimensions": dims, "rowLimit": 50}).execute()
                rows = r.get("rows", [])
                print(f"\n== 검색 실적 90일 {dims}: {len(rows)}줄 ==")
                for x in rows[:50]:
                    print(f"  {' | '.join(x['keys'])} · 노출 {x['impressions']:.0f} 클릭 {x['clicks']:.0f} 순위 {x['position']:.1f}")
            except Exception as e:
                print(f"검색 실적 {dims} 실패 {type(e).__name__}: {str(e)[:200]}")
        print("\n== URL 검사 ==")
        try:
            print("\n== 사이트맵(구글이 받은 것) ==")
            for m in svc.sitemaps().list(siteUrl=gsc.SITE).execute().get("sitemap", []):
                print(f"  {m.get('path')} 받음 {m.get('lastDownloaded')} 경고 {m.get('warnings')} 오류 {m.get('errors')} 보류 {m.get('isPending')} 내용 {m.get('contents')}")
        except Exception as e:
            print("사이트맵 목록 실패", type(e).__name__, str(e)[:150])
        for u in PAGES[:6]:
            try:
                ir = svc.urlInspection().index().inspect(body={"inspectionUrl": u, "siteUrl": gsc.SITE}).execute()["inspectionResult"]
                x = ir.get("indexStatusResult", {})
                print(f"  {u} → {x.get('verdict')} / {x.get('coverageState')} / 크롤 {x.get('lastCrawlTime')} / {x.get('pageFetchState')} / "
                      f"robots {x.get('robotsTxtState')} / 색인허용 {x.get('indexingState')} / 구글 canonical {x.get('googleCanonical')} / 참조 {x.get('referringUrls')}")
            except Exception as e:
                print(f"  {u} 검사 실패 {type(e).__name__}: {str(e)[:150]}")
        try:
            print("\n== 사이트 목록(서비스 계정이 보는 속성) ==")
            for s in svc.sites().list().execute().get("siteEntry", []):
                print("  ", s)
        except Exception as e:
            print("사이트 목록 실패", type(e).__name__)
    print("\n== 화면 머리말 ==")
    for u in PAGES:
        print(head_info(u))
    return 0


if __name__ == "__main__":
    sys.exit(main())
