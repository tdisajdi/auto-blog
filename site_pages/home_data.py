"""첫 화면 '직접 재는 숫자' 묶음(12-23 사용자 확인 B안, 시안 lab/mock/home-data). 숫자는 매일 아침 data_hub refresh 뒤에 바뀜.
첫 화면 틀(front-page.html)의 {{HOME_DATA}} 자리에는 동기화 블록 번호만 들어가고, 내용은 그 블록을 API로 고침 → 매일 틀을 올리지 않아도 되고
숫자가 HTML에 그대로 있어 검색엔진도 읽음. 블록을 못 찾으면 숫자 없는 판(이름·설명·링크)을 틀에 바로 넣음.
낡은 숫자: 만들 때 자료가 없거나 3일 넘었으면 숫자를 안 넣고, 갱신이 멈추면 머리글 JS가 data-asof를 보고 숫자만 감춤(.hd-old)."""
import html
import json
import os
import re
from datetime import date, datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
U = "https://ondo99.com"
SLUG = "ondo-home-data"
WORD = ["꽁꽁", "쌀쌀", "보통", "따뜻", "뜨거움"]
MONTH = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
OLD_DAYS = 3        # 갱신이 이만큼 넘게 멈추면 숫자를 감춤
CLOSE_DAYS = 6      # 종가 날짜는 연휴로 더 벌어질 수 있음(추석·설 닷새)
TWINS = [("S&P500", "sp500"), ("나스닥100", "nasdaq100"), ("배당다우존스", "us-dividend-dowjones"), ("코스피200", "kospi200")]
e = html.escape


def _load(name):
    try:
        with open(os.path.join(ROOT, "lab", name), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _fresh(d, today, days):
    try:
        return timedelta(0) <= today - date.fromisoformat(d) + timedelta(days=1) and (today - date.fromisoformat(d)).days <= days
    except (TypeError, ValueError):
        return False


def _md(d):
    return d[5:]


def _when(days, now=None):
    """[(이름, 날짜)] → '12-22 종가'. 시장마다 마지막 거래일이 다르면 따로 적고, 한국 장이 안 끝난 오늘 값은 '장중'(손으로 낮에 갱신할 때)."""
    if not days:
        return ""
    now = now or datetime.now(timezone(timedelta(hours=9)))
    lab = lambda d: _md(d) + (" 장중" if d == f"{now:%Y-%m-%d}" and (now.hour, now.minute) < (15, 40) else " 종가")
    if len({d for _, d in days}) == 1:
        return lab(days[0][1])
    return " · ".join(f"{e(n)} {lab(d)}" for n, d in days)


def temps(heat, today):
    """[(이름, 온도, 말)], 날짜 - 체온계 자료(lab/heat.json)의 코스피·S&P 500."""
    d = heat.get("data") or heat
    w = {x["t"]: x for x in d.get("world", [])}
    out = [(nm, w[t]["temp"], w[t]["date"]) for t, nm in (("^KS11", "코스피"), ("^GSPC", "S&P 500")) if t in w]
    if len(out) < 2 or not all(_fresh(x[2], today, CLOSE_DAYS) for x in out):
        return [], []
    return [(n, t, WORD[min(4, int(t // 20))]) for n, t, _ in out], [(x[0], x[2]) for x in out]


def drops(heat, t8, today):
    """고점 대비 낙폭: 연표(주 1회)의 역대 최고 종가와 체온계의 매일 종가 가운데 높은 쪽을 고점으로 삼아 오늘 종가로 다시 잼."""
    det, now, out = (heat.get("data") or heat).get("detail", {}), t8.get("now", {}), []
    for t, k, nm in (("^KS11", "kospi", "코스피"), ("^GSPC", "spx", "S&P 500")):
        days, n = (det.get(t) or {}).get("days") or [], now.get(k)
        if not days or not n or not _fresh(days[-1][0], today, CLOSE_DAYS):
            return [], []
        top = max([(n["high"], n["high_date"])] + [(x[2], x[0]) for x in days])
        out.append((nm, round((days[-1][2] / top[0] - 1) * 100, 1), top[1], days[-1][0]))
    return [x[:3] for x in out], [(x[0], x[3]) for x in out]


def board(items, today):
    """온도판 자료 → {티커: (값, 위치)}. items: [{t, value, pos, as_of}] (온도판 페이지의 data-json과 같은 꼴)."""
    out = {}
    for x in items or []:
        if x["t"] in ("KRW=X", "^TNX", "GC=F") and _fresh(x["as_of"], today, CLOSE_DAYS):
            out[x["t"]] = (float(str(x["value"]).replace(",", "")), int(x["pos"]))
    return out if len(out) == 3 else {}


def facts(today):
    """줄 목록의 숫자 - 각 자료 페이지를 만든 같은 파일에서 다시 읽음."""
    out = {}
    try:
        from site_pages import twin_table as tt
        fees = [r["fee"] for r in tt.rows_for(_load("twin_table.json"), "S&P500") if r.get("fee")]
        out["twin"] = f"S&P500 총보수 연 {min(fees):g}~{max(fees):g}%"
    except Exception as ex:      # 숫자 하나 못 읽어도 묶음은 나와야 함
        print("비교표 보수 범위 건너뜀:", type(ex).__name__)
    try:
        from site_pages.fiscal_g20 import level
        g = _load("fiscal_g20.json")
        kr = next(r for r in g["rows"] if r["iso"] == "KOR")
        out["g20"] = f"한국 {kr['temp']}° {level(kr['temp'])} ({g['year']}년)"
    except Exception as ex:
        print("G20 숫자 건너뜀:", type(ex).__name__)
    try:
        m = _load("market_map.json")
        us = next(r for r in m["rows"] if r["code"] == "USA")
        if us["cap"][0] == m["world"][0]:
            out["map"] = f"미국 몫 {us['cap'][1] / m['world'][1] * 100:.0f}% ({us['cap'][0]}년)"
    except Exception as ex:
        print("시장 지도 숫자 건너뜀:", type(ex).__name__)
    return out


def _bars(rows):
    return '<ul class="hd-bars hd-live">' + "".join(
        f'<li><span>{e(n)}</span><b>{v}</b><i><u></u><s style="left:{p}%"></s></i><small>{p}°</small></li>' for n, v, p in rows) + "</ul>"


def _card(url, name, tag, q, mid, when, suffix=" 기준"):
    small = f'<small class="hd-live">{when}</small>' if mid else ""
    foot = f'<span class="hd-live">{when}{suffix}</span>' if mid else "<span></span>"
    return (f'<a class="hd-card{"" if mid else " is-nonum"}" href="{U}{url}"><div class="hd-top"><b>{e(name)}</b><span class="o-px">{tag}</span>{small}</div>'
            f'<p class="hd-q">{e(q)}</p>{mid}<div class="hd-foot">{foot}<i>→</i></div></a>')


def _row(name, q, url="", num="", links=(), cls=""):
    nm = f'<a href="{U}{url}"><strong>{e(name)}</strong></a>' if url else f"<strong>{e(name)}</strong>"
    lk = '<span class="hd-lk">' + "".join(f'<a href="{U}{u}">{e(n)}</a>' for n, u in links) + "</span>" if links else ""
    em = f'<em{" class=" + chr(34) + "hd-live" + chr(34) if cls else ""}>{e(num)}</em>' if num else ""      # 날마다 바뀌는 건 휴대폰 연표 줄뿐 - 해마다·가끔 바뀌는 숫자는 안 감춤
    go = f'<a class="hd-go" href="{U}{url}" aria-hidden="true" tabindex="-1">→</a>' if url else ""
    return f'<li{" class=" + chr(34) + cls + chr(34) if cls else ""}>{nm}<span class="hd-rq">{e(q)}</span>{lk}{em}{go}</li>'


def render(items=None, today=None, heat=None, now=None):
    """items: 온도판 자료. None이면 온도판 숫자 없이."""
    from site_pages import data_hub as dh
    if today is None:
        today = datetime.now(timezone(timedelta(hours=9))).date()
    heat = _load("heat.json") if heat is None else heat
    tp, tp_d = temps(heat, today)
    dd, dd_d = drops(heat, _load("t8_timeline.json"), today)
    bd, f = board(items, today), facts(today)
    n = len(dh.DAILY) + len(dh.TABLES)
    chips = ('<div class="hd-chips hd-live">' + "".join(
        f'<em class="t{min(4, int(t // 20))}"><span>{e(nm)}</span><b>{t:.0f}°</b>{w}</em>' for nm, t, w in tp) + "</div>") if tp else ""
    neg = lambda v: f"−{abs(v):.1f}%" if v < 0 else "0.0%"
    dds = ('<ul class="hd-dd hd-live">' + "".join(
        f"<li><span>{e(nm)}</span><b>{neg(v)}</b><small>{_md(p)} 고점 대비</small></li>" for nm, v, p in dd) + "</ul>") if dd else ""
    ko_b = en_b = ""
    if bd:
        fx, tn, au = bd["KRW=X"], bd["^TNX"], bd["GC=F"]
        ko_b = _bars([("원/달러", f"{fx[0]:,.1f}원", fx[1]), ("미국 10년물", f"{tn[0]:.3f}%", tn[1]), ("금", f"{au[0]:,.0f}달러", au[1])])
        en_b = _bars([("USD/KRW", f"{fx[0]:,.1f}", fx[1]), ("US 10Y", f"{tn[0]:.3f}%", tn[1]), ("Gold", f"${au[0]:,.0f}", au[1])])
    t = f"{today:%m-%d}"
    big = [_card("/market-heat-index/", "시장 체온계", "HEAT", "코스피·S&P 500은 지금 과열일까, 얼어붙었을까?", chips, _when(tp_d, now)),
           _card("/ondo-board/", "온도판", "BOARD", "환율·금리·금은 지난 1년 범위 중 어디쯤인가?", ko_b, f"{t} 아침"),
           _card("/market-events-timeline/", "증시 폭락·급등 연표", "TIMELINE", "큰 폭락 뒤 되찾는 데 얼마나 걸렸나?", dds, _when(dd_d, now))]
    rows = [_row("증시 폭락·급등 연표", "큰 폭락 뒤 되찾는 데 얼마나 걸렸나", "/market-events-timeline/",
                 f"코스피 고점 대비 {neg(dd[0][1])}" if dd else "", cls="hd-monly"),
            _row("같은 지수 ETF 비교표", "보수·괴리율·거래대금을 한 표로", num=f.get("twin", ""), links=[(a, f"/{s}-etf-compare/") for a, s in TWINS]),
            _row("대형주 실적·PER 비교표", "미국·한국 대형주를 같은 기준으로", "/large-cap-ratio-table/"),
            _row("G20 국가부채 순위", "나라 빚은 GDP의 몇 %인가", "/g20-fiscal-temperature/", f.get("g20", "")),
            _row("세계 주식시장 지도", "나라별 시가총액과 투자하는 길", "/world-stock-markets/", f.get("map", "")),
            _row("세금·계좌 숫자", "양도세 공제·ISA 한도를 법령 원문으로", "/tax-account-numbers/", "11-22 원문 확인")]
    en = _card("/en/ondo-board-en/", "ONDO Board", "BOARD", "Where do the exchange rate, rates and gold sit in their 1-year range?",
               en_b, f"{MONTH[today.month - 1]} {today.day} morning", "")
    asof = f'data-asof="{today:%Y-%m-%d}"'
    return ('<!-- wp:html -->\n'
            f'<section class="o-sec hd o-ko" id="o-data" {asof}><div class="o-wrap"><div class="o-sec-head"><h2>직접 재는 숫자</h2><span class="o-px">DATA · {n} PAGES</span></div>'
            f'<div class="hd-grid">{"".join(big)}</div><ul class="hd-rows">{"".join(rows)}</ul>'
            f'<a class="hd-all" href="{U}/data/">자료 {n}개 모두 보기 →</a></div></section>\n'
            f'<section class="o-sec hd o-en" {asof}><div class="o-wrap"><div class="o-sec-head"><h2>Numbers we measure</h2><span class="o-px">DATA</span></div>'
            f'<div class="hd-grid n1">{en}</div><a class="hd-all" href="{U}/en/ondo-board-en/">Open the board →</a></div></section>\n'
            '<!-- /wp:html -->')


def _api():
    import blog_engine as be
    return {"Authorization": f"Bearer {be.WP_OAUTH_TOKEN}"}, f"https://public-api.wordpress.com/wp/v2/sites/{be.WP_SITE_ID}/blocks"


def find(session=None):
    """동기화 블록 번호. 아직 없으면 None, 못 물어보면 예외."""
    import requests
    h, base = _api()
    r = (session or requests).get(base, headers=h, params={"slug": SLUG, "_fields": "id,slug,status"}, timeout=30)
    r.raise_for_status()
    return next((x["id"] for x in r.json() if x.get("slug") == SLUG), None)


def live_items():
    """따로 돌릴 때(data-hub-refresh): 공개된 온도판 페이지에 있는 같은 숫자를 읽음."""
    import requests
    try:
        s = requests.get(U + "/ondo-board/", headers={"User-Agent": "Mozilla/5.0"}, timeout=40).text
        return json.loads(html.unescape(re.search(r'id="ondo-board-data"[^>]*data-json="([^"]*)"', s).group(1)))["items"]
    except Exception as ex:
        print("온도판 숫자 못 읽음:", type(ex).__name__)
        return None


def refresh(items=None, session=None):
    """블록 내용을 오늘 숫자로 바꿈(없으면 새로 만듦)."""
    import requests
    s = session or requests
    content = render(items if items is not None else live_items())
    h, base = _api()
    i = find(s)
    r = s.post(f"{base}/{i}" if i else base, headers=h, timeout=60,
               json={"content": content} if i else {"content": content, "title": "첫 화면 자료 묶음(자동 갱신)", "slug": SLUG, "status": "publish"})
    ok = r.status_code in (200, 201)
    print(f"{'✅' if ok else '❌'} 첫 화면 자료 묶음: {'바꿈' if i else '새로 만듦'} {r.status_code} {(r.json() or {}).get('id') if ok else r.text[:200]}"
          f" · 온도판·체온·낙폭 숫자 {content.count('hd-bars hd-live') // 2}/{content.count('hd-chips hd-live')}/{content.count('hd-dd hd-live')}")
    return 0 if ok else 1


def slot():
    """틀에 넣을 것: 블록 번호, 못 찾으면 숫자 없는 판."""
    try:
        i = find()
        if i:
            print("첫 화면 자료 묶음 블록:", i)
            return f'<!-- wp:block {{"ref":{i}}} /-->'
    except Exception as ex:
        print("첫 화면 자료 블록 못 찾음:", type(ex).__name__)
    print("⚠️ 첫 화면에 숫자 없는 판을 넣음 - data-hub-refresh 뒤 theme-push 다시")
    return render(None, heat={})
