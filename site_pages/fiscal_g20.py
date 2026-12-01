"""G20 나라 재정 한눈에 - 한 페이지 표(2026-12-01 사용자: 'G20을 한 페이지에 다 넣어 한 곳에서 보게').
11-26 결정(나라별 재정 페이지 + 온도 지수, 12-10 신청 전)을 나라마다 페이지 대신 한 페이지 표로 줄인 판.

  python site_pages/fiscal_g20.py preview   # 자료만 받아 lab/fiscal_g20.html·json (올리지 않음) - 깃허브 실행 site_pages=fiscal-g20
  python site_pages/fiscal_g20.py draft     # 비공개 초안 페이지로 (공개는 사용자 확인 뒤)
  python site_pages/fiscal_g20.py publish   # 공개(사용자 확인 뒤), 이미 공개면 숫자만 갱신

자료(모두 코드가 받아 계산, 숫자를 손으로 적지 않음):
- IMF 세계경제전망(WEO) DataMapper: 정부부채/GDP(GGXWDG_NGDP)·재정수지/GDP(GGXCNL_NGDP)·경상수지/GDP(BCA_NGDPD)·물가 상승률(PCPIPCH)
- 세계은행 WDI FI.RES.TOTL.MO: 외환보유액(금 포함)이 수입 몇 달 치인가
온도(°): 지표마다 '전 세계 나라 가운데 이 나라가 극단 쪽 몇 %인가'(백분위)를 내고 평균. 높을수록 '보통 나라들보다 한쪽으로 치우침'이지
좋다·나쁘다·위험 판정이 아니다(BOARD 원칙). 공식 신용등급이 아니며 신용등급 흉내(AAA 등)를 쓰지 않는다.
"""
import html
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

SLUG = "g20-fiscal-temperature"
TITLE = "G20 국가부채 순위와 재정 온도"   # 12-01: 휴대폰 제목 4줄 → 2줄, 실제 검색어(국가부채 순위) 앞에
IMF = "https://www.imf.org/external/datamapper/api/v1/{ind}"
IMF_PAGE = "https://www.imf.org/external/datamapper/{ind}@WEO"
WB = "https://api.worldbank.org/v2/country/all/indicator/{ind}"
WB_PAGE = "https://data.worldbank.org/indicator/{ind}"

# G20 회원 나라 19곳(유럽연합·아프리카연합은 나라가 아니라 표에서 뺌 - 페이지에 밝힘). (ISO3, 한국어, 영어)
G20 = [("ARG", "아르헨티나", "Argentina"), ("AUS", "호주", "Australia"), ("BRA", "브라질", "Brazil"), ("CAN", "캐나다", "Canada"),
       ("CHN", "중국", "China"), ("FRA", "프랑스", "France"), ("DEU", "독일", "Germany"), ("IND", "인도", "India"),
       ("IDN", "인도네시아", "Indonesia"), ("ITA", "이탈리아", "Italy"), ("JPN", "일본", "Japan"), ("KOR", "한국", "Korea"),
       ("MEX", "멕시코", "Mexico"), ("RUS", "러시아", "Russia"), ("SAU", "사우디아라비아", "Saudi Arabia"),
       ("ZAF", "남아프리카공화국", "South Africa"), ("TUR", "튀르키예", "Türkiye"), ("GBR", "영국", "United Kingdom"),
       ("USA", "미국", "United States")]
# (키, 이름, 단위, 출처, 지표 코드, 온도 방향: +1이면 값이 클수록 극단, -1이면 작을수록)
IND = [("debt", "정부부채(GDP 대비)", "%", "imf", "GGXWDG_NGDP", +1),
       ("balance", "재정수지(GDP 대비)", "%", "imf", "GGXCNL_NGDP", -1),
       ("ca", "경상수지(GDP 대비)", "%", "imf", "BCA_NGDPD", -1),
       ("cpi", "물가 상승률", "%", "imf", "PCPIPCH", +1),
       ("reserves", "외환보유액(수입 몇 달)", "개월", "wb", "FI.RES.TOTL.MO", -1)]
# 12-01: 정렬용(온도에는 안 들어감) - 경제 규모(IMF NGDPD, 10억 달러)와 IMF WEO 분류(선진국/신흥·개도국)
GDP_CODE = "NGDPD"
ADVANCED = {"AUS", "CAN", "FRA", "DEU", "ITA", "JPN", "KOR", "GBR", "USA"}
LEVELS = [(20, "차가움"), (40, "서늘함"), (60, "보통"), (80, "따뜻함"), (101, "뜨거움")]
COMPARE_YEARS = 10      # '10년 전 대비'(5년 전이면 2020 코로나 해라 비교가 비뚤어짐)


def imf_series(ind):
    """IMF DataMapper → {ISO3: {연도: 값}} (전 세계 나라, 묶음 코드 포함 - 묶음은 나중에 걸러짐)."""
    import requests
    j = requests.get(IMF.format(ind=ind), timeout=60).json()
    raw = (j.get("values") or {}).get(ind) or {}
    return {k: {int(y): float(v) for y, v in d.items() if v is not None} for k, d in raw.items() if isinstance(d, dict)}


def wb_series(ind):
    """세계은행 전 나라 → {ISO3: {연도: 값}} (지역·소득 묶음은 iso3 코드가 있어도 나라 목록과 겹치는 것만 씀)."""
    import requests
    out, page = {}, 1
    while True:
        j = requests.get(WB.format(ind=ind), params={"format": "json", "per_page": 20000, "date": "2010:2030", "page": page},
                         timeout=60).json()
        if not isinstance(j, list) or len(j) < 2 or not j[1]:
            break
        for row in j[1]:
            if row.get("value") is not None and row.get("countryiso3code"):
                out.setdefault(row["countryiso3code"], {})[int(row["date"])] = float(row["value"])
        if page >= int(j[0].get("pages") or 1):
            break
        page += 1
    return out


def percentile(value, others, direction):
    """value가 others(전 세계 같은 해 값) 가운데 '극단 쪽'으로 몇 %인가(0~100). direction -1이면 작을수록 극단."""
    xs = [o * direction for o in others]
    v = value * direction
    if len(xs) < 20:
        return None
    below = sum(x < v for x in xs) + 0.5 * sum(x == v for x in xs)
    return round(below / len(xs) * 100)


def level(t):
    return next(name for cut, name in LEVELS if t < cut)


def compute(series, year):
    """series: {키: {ISO3: {연도: 값}}} → 표 줄 목록. 연도는 나라마다 '그 해 값이 없으면 가장 최근 값'(연도를 같이 적음)."""
    countries = set().union(*[set(s) for s in series.values()]) if series else set()
    rows = []
    for iso, ko, en in G20:
        r = {"iso": iso, "ko": ko, "en": en, "cells": {}, "pcts": {}}
        for key, _, _, _, _, direction in IND:
            s = (series.get(key) or {}).get(iso) or {}
            ys = sorted(y for y in s if y <= year)
            if not ys:
                continue
            y = ys[-1]
            past = s.get(y - COMPARE_YEARS)
            others = [d[y] for c, d in (series.get(key) or {}).items() if y in d and c in countries and len(c) == 3]
            r["cells"][key] = {"year": y, "v": s[y], "past": past}
            p = percentile(s[y], others, direction)
            if p is not None:
                r["pcts"][key] = p
        g = (series.get("gdp") or {}).get(iso) or {}
        gy = sorted(y for y in g if y <= year)
        r["gdp"] = {"year": gy[-1], "v": g[gy[-1]]} if gy else None
        r["group"] = "advanced" if iso in ADVANCED else "emerging"
        ps = list(r["pcts"].values())
        r["temp"] = round(sum(ps) / len(ps)) if len(ps) >= 3 else None
        rows.append(r)
    rows.sort(key=lambda r: -(r["temp"] if r["temp"] is not None else -1))
    return rows


def collect(year=None):
    import datetime
    year = year or datetime.date.today().year - 1        # 지난해 값(올해는 IMF 전망치라 뺌)
    series = {}
    for key, _, _, src, code, _ in IND:
        try:
            series[key] = imf_series(code) if src == "imf" else wb_series(code)
        except Exception as e:
            print(f"⚠️ {code} 받기 실패: {type(e).__name__}")
            series[key] = {}
    try:
        series["gdp"] = imf_series(GDP_CODE)
    except Exception as e:
        print(f"⚠️ {GDP_CODE} 받기 실패: {type(e).__name__}")
    # IMF 묶음 코드(유럽연합·세계 등)는 3글자가 아니거나 나라가 아님 - 세계은행 나라 목록(묶음 빼고)으로 거름
    try:
        import requests
        meta = requests.get("https://api.worldbank.org/v2/country", params={"format": "json", "per_page": 400}, timeout=40).json()[1]
        nations = {m["id"] for m in meta if (m.get("region") or {}).get("value") != "Aggregates"}
        series = {k: {c: d for c, d in v.items() if c in nations} for k, v in series.items()}
    except Exception as e:
        print(f"⚠️ 나라 목록 받기 실패({type(e).__name__}) - 3글자 코드만으로 거름")
    return {"year": year, "rows": compute(series, year)}


# ── 화면(12-01 T16 디자인 지부 시안 PR 563 → 사용자 '알아서 최선으로'). 색·모양은 theme/ondo.css의 .g20 클래스만(인라인 색 없음, L30).
#    글은 모두 HTML에 그대로(검색엔진이 봄), 정렬·지도 누르기·풍선만 작은 스크립트.
SHORT = {"debt": ("정부부채", "GDP 대비"), "balance": ("재정수지", "GDP 대비"), "ca": ("경상수지", "GDP 대비"),
         "cpi": ("물가 상승률", "한 해"), "reserves": ("외환보유액", "수입 몇 달 치")}
TIP = {"temp": "다섯 숫자가 전 세계 나라 가운데 얼마나 한쪽 끝에 있는지를 0~100°로 모은 ondo 계산입니다. 높다고 위험하다는 판정은 아닙니다.",
       "debt": "정부가 진 빚을 그 나라 한 해 경제 규모(GDP)로 나눈 값입니다. 100%면 한 해 경제만큼 빚이 있다는 뜻입니다.",
       "balance": "정부가 한 해 번 돈에서 쓴 돈을 뺀 값을 GDP로 나눈 것입니다. 마이너스면 적자입니다.",
       "ca": "물건·서비스를 사고팔고 해외에서 번 돈까지 합친 나라 밖 거래의 결과(GDP 대비)입니다. 마이너스면 나라 밖으로 나간 돈이 더 많았습니다.",
       "cpi": "한 해 동안 물가가 오른 비율입니다.",
       "reserves": "중앙은행이 가진 달러 등 외화(금 포함)로 수입을 몇 달 치 낼 수 있는지입니다."}
RANK = {"debt": "정부부채 비율이 가장 높은 3나라", "balance": "재정 적자가 가장 큰 3나라", "ca": "경상수지 적자가 가장 큰 3나라",
        "cpi": "물가 상승률이 가장 높은 3나라", "reserves": "외환보유액이 가장 적은 3나라"}
# 지도 위 점 자리(위도, 경도) - 유럽 4나라는 겹치지 않게 조금 옮김(시안 그대로)
POS = {"USA": (39, -98), "CAN": (56, -106), "MEX": (23, -102), "BRA": (-10, -52), "ARG": (-34, -64), "GBR": (56, -4), "FRA": (46, 0),
       "DEU": (53, 13), "ITA": (41, 15), "RUS": (60, 60), "TUR": (39, 35), "SAU": (24, 45), "ZAF": (-29, 24), "IND": (22, 79),
       "CHN": (35, 104), "KOR": (36, 128), "JPN": (36, 138), "IDN": (-2, 118), "AUS": (-25, 134)}
PRESSED = ' aria-pressed="true"'
UP = {"debt": -1, "cpi": -1, "balance": 1, "ca": 1, "reserves": 1}    # 지표별 정렬: 온도를 올리는 쪽이 위로(-1 = 큰 값이 위)


def lv(t):
    return 0 if t < 20 else 1 if t < 40 else 2 if t < 60 else 3 if t < 80 else 4


def _num(v, sign=False):
    v = 0.0 if abs(v) < 0.05 else v
    return f"{'+' if sign and v > 0 else ''}{v:,.1f}".replace("-", "−")


def _unit(u, diff=False):
    return ("%p" if diff else "%") if u == "%" else "개월"


def _bar(t):
    now = min(19, round(t / 100 * 19))
    cells = "".join(f'<i class="{("t%d" % min(4, i * 5 // 20)) if i <= now else ""}{" is-now" if i == now else ""}"></i>' for i in range(20))
    return f'<span class="g-bar" role="img" aria-label="{t}°">{cells}</span>'


def _cell(r, key, unit, year):
    c = r["cells"].get(key)
    if not c:
        return '<span class="g-na">자료 없음</span>'
    p = r["pcts"].get(key)
    chip = f'<i class="g-chip t{"x" if p is None else lv(p)}" title="{"" if p is None else f"{p} 백분위"}"></i>'
    sup = f"<sup>{c['year']}</sup>" if c["year"] < year else ""
    out = f"<b>{chip}{_num(c['v'])}{_unit(unit)}{sup}</b>"
    if c["past"] is not None:
        out += f"<small>{_num(c['v'] - c['past'], True)}{_unit(unit, True)}</small>"
    return out


def _term(label, key):
    tip = html.escape(TIP[key])
    return f'<span class="o-term" tabindex="0" role="button" aria-label="{html.escape(label)}: {tip}">{html.escape(label)}<span class="o-tip">{tip}</span></span>'


def _data_attrs(r):
    vals = {"temp": r["temp"], "gdp": (r.get("gdp") or {}).get("v")}
    vals.update({k: (r["cells"].get(k) or {}).get("v") for k, *_ in IND})
    return " ".join(f'data-{k}="{"" if v is None else round(v, 3)}"' for k, v in vals.items()) + \
        f' data-name="{html.escape(r["ko"])}" data-group="{r.get("group", "")}" data-iso="{r["iso"]}"'


def _map(rows):
    m = json.load(open(os.path.join(ROOT, "site_pages", "data", "g20_worldmap.json"), encoding="utf-8"))
    c = 6
    land = "".join(f'<rect x="{x * c}" y="{y * c}" width="{c - 1}" height="{c - 1}"/>'
                   for y, row in enumerate(m["map"]) for x, v in enumerate(row) if v == "1")
    dots = ""
    for r in rows:
        if r.get("temp") is None or r["iso"] not in POS:
            continue
        la, lo = POS[r["iso"]]
        x, y = int((lo + 180) // m["S"]) * c, int((m["top"] - la) // m["S"]) * c
        dots += (f'<a href="#g-r-{r["iso"]}" class="g-dot t{lv(r["temp"])}" data-iso="{r["iso"]}"><title>{html.escape(r["ko"])} {r["temp"]}°</title>'
                 f'<rect x="{x - 3}" y="{y - 3}" width="{c + 5}" height="{c + 5}"/></a>')
    return (f'<details class="g-map" open><summary>세계지도로 보기</summary><svg viewBox="0 0 {m["cols"] * c} {m["rows"] * c}" role="img" '
            f'aria-label="G20 나라를 온도 색으로 찍은 세계지도"><g class="g-land">{land}</g>{dots}</svg>'
            '<p class="g-maphint">네모를 누르면 표의 그 나라로 갑니다.</p></details>')


SCRIPT = """<script>(function(){var R=document.querySelector('.g20');if(!R)return;
var ST={sort:'temp',grp:'all'},UP={debt:-1,cpi:-1,balance:1,ca:1,reserves:1};
function key(el,k){var v=el.getAttribute('data-'+k);return v===''||v===null?null:parseFloat(v);}
function order(box,sel){var it=[].slice.call(box.querySelectorAll(sel)),k=ST.sort;
 it.sort(function(a,b){if(k==='name')return a.getAttribute('data-name').localeCompare(b.getAttribute('data-name'),'ko');
  var d=(k==='temp'||k==='gdp')?-1:UP[k],va=key(a,k),vb=key(b,k);if(va===null)return 1;if(vb===null)return -1;return d*(va-vb);});
 var n=0;it.forEach(function(el){var show=ST.grp==='all'||el.getAttribute('data-group')===ST.grp;el.style.display=show?'':'none';
  if(show){n++;var g=el.querySelector('.g-rank');if(g)g.textContent=n;}box.appendChild(el);});}
function redraw(){order(R.querySelector('.g-table tbody'),'tr');order(R.querySelector('.g-list'),'li');}
[].forEach.call(R.querySelectorAll('.g-seg button'),function(b){b.addEventListener('click',function(){var g=b.parentNode;
 [].forEach.call(g.querySelectorAll('button'),function(x){x.removeAttribute('aria-pressed');});b.setAttribute('aria-pressed','true');
 ST[g.getAttribute('data-k')]=b.getAttribute('data-v');if(g.getAttribute('data-k')==='sort')R.querySelector('.g-sel select').value='';redraw();});});
R.querySelector('.g-sel select').addEventListener('change',function(e){if(!e.target.value)return;ST.sort=e.target.value;
 [].forEach.call(R.querySelectorAll('.g-seg[data-k="sort"] button'),function(x){x.removeAttribute('aria-pressed');});redraw();});
function go(iso){var mob=innerWidth<=620,el=document.getElementById((mob?'g-l-':'g-r-')+iso);if(!el)return;
 [].forEach.call(R.querySelectorAll('.is-hit'),function(x){x.classList.remove('is-hit');});el.classList.add('is-hit');
 if(mob){var d=el.querySelector('details');if(d)d.open=true;}el.scrollIntoView({behavior:'smooth',block:'center'});}
[].forEach.call(R.querySelectorAll('.g-dot'),function(a){a.addEventListener('click',function(e){e.preventDefault();go(a.getAttribute('data-iso'));});});
R.addEventListener('click',function(e){var t=e.target.closest('.o-term');[].forEach.call(R.querySelectorAll('.o-term.is-open'),function(x){if(x!==t)x.classList.remove('is-open');});if(t)t.classList.toggle('is-open');});
if(innerWidth<=620){var m=R.querySelector('.g-map');if(m)m.removeAttribute('open');}
})();</script>"""


def build_html(data):
    """자료 → 페이지 본문 HTML(인터넷 없이 시험할 수 있게 계산과 분리)."""
    year, rows = data["year"], [r for r in data["rows"]]
    names = ["차가움", "서늘함", "보통", "따뜻함", "뜨거움"]
    hot = [r for r in rows if r.get("temp") is not None][:3]
    kr = next((r for r in rows if r["iso"] == "KOR"), None)
    intro = ("<p>나라 살림이 어떤 상태인지 보여 주는 숫자 다섯 가지를 G20 19개 나라에 대해 한 표에 모았습니다. "
             "정부가 진 빚, 한 해 나라 살림의 적자·흑자, 다른 나라와 거래해 남긴 돈, 물가, 외환보유액입니다. "
             + (f"{year}년 자료로 보면 온도가 가장 높은 나라는 {', '.join(r['ko'] for r in hot)}입니다. " if hot else "")
             + (f"한국은 {kr['temp']}°({level(kr['temp'])})입니다." if kr and kr.get("temp") is not None else "") + "</p>")
    seg = lambda k, arr: (f'<div class="g-seg" data-k="{k}">' + "".join(
        f'<button type="button" data-v="{v}"{PRESSED if i == 0 else ""}>{l}</button>' for i, (v, l) in enumerate(arr)) + "</div>")
    ctrl = ('<div class="g-ctrl">' + seg("sort", [("temp", "온도순"), ("gdp", "경제 규모순"), ("name", "가나다")])
            + '<label class="g-sel"><span>지표별</span><select><option value="">—</option>'
            + "".join(f'<option value="{k}">{SHORT[k][0]}</option>' for k, *_ in IND) + "</select></label>"
            + seg("grp", [("all", "전체"), ("advanced", "선진국"), ("emerging", "신흥국")]) + "</div>")
    legend = ('<div class="g-legend"><span class="g-scale">' + "".join(f'<span><i class="g-chip t{i}"></i>{n}</span>' for i, n in enumerate(names))
              + f'</span><span class="g-lnote">숫자 앞 작은 네모 = 그 숫자가 전 세계 나라 가운데 어디쯤인지(따뜻할수록 한쪽 끝). '
              f'아래 작은 숫자 = {year - COMPARE_YEARS}년과의 차이.</span></div>')
    trs, lis = [], []
    for i, r in enumerate(rows, 1):
        t = r.get("temp")
        kr_cls = ' class="is-kr"' if r["iso"] == "KOR" else ""
        temp_td = (f'{_bar(t)}<span class="g-deg t{lv(t)}">{t}°</span><span class="g-lv">{level(t)}</span>') if t is not None else '<span class="g-na">자료 부족</span>'
        trs.append(f'<tr id="g-r-{r["iso"]}"{kr_cls} {_data_attrs(r)}><th><span class="g-rank">{i}</span>{html.escape(r["ko"])}</th>'
                   f'<td class="g-temp">{temp_td}</td>' + "".join(f"<td>{_cell(r, k, u, year)}</td>" for k, _, u, *_ in IND) + "</tr>")
        dl = "".join(f'<dt>{_term(SHORT[k][0], k)} <small>{SHORT[k][1]}</small></dt><dd>{_cell(r, k, u, year)}</dd>' for k, _, u, *_ in IND)
        summ = (f'{_bar(t)}<span class="g-deg t{lv(t)}">{t}°</span>') if t is not None else '<span></span><span class="g-na">-</span>'
        lis.append(f'<li id="g-l-{r["iso"]}"{kr_cls} {_data_attrs(r)}><details{" open" if r["iso"] == "KOR" else ""}><summary>'
                   f'<span class="g-rank">{i}</span><b class="g-name">{html.escape(r["ko"])}</b>{summ}</summary><dl>{dl}</dl></details></li>')
    head = (f'<th>나라</th><th>{_term("온도", "temp")}</th>'
            + "".join(f"<th>{_term(SHORT[k][0], k)}<small>{SHORT[k][1]}</small></th>" for k, *_ in IND))
    table = f'<div class="g-tablewrap"><table class="g-table"><thead><tr>{head}</tr></thead><tbody>{"".join(trs)}</tbody></table></div>'
    lst = f'<ol class="g-list">{"".join(lis)}</ol>'
    ranks = []
    for k, _, u, *_ in IND:
        have = [r for r in rows if k in r["cells"]]
        top = sorted(have, key=lambda r: UP[k] * r["cells"][k]["v"])[:3]
        ranks.append(f"<li><b>{RANK[k]}</b>: " + ", ".join(f"{html.escape(r['ko'])} {_num(r['cells'][k]['v'])}{_unit(u)}" for r in top) + "</li>")
    ranks_html = f'<div class="g-ranks"><p class="g-ranksh">지표별 순위 ({year}년)</p><ul>{"".join(ranks)}</ul></div>'
    late = [f"{r['ko']}({', '.join(sorted({str(c['year']) for c in r['cells'].values() if c['year'] < year}))}년)"
            for r in rows if any(c["year"] < year for c in r["cells"].values())]
    gloss = '<dl class="g-gloss">' + "".join(f"<dt>{l}</dt><dd>{html.escape(TIP[k])}</dd>" for k, l in
                                             [("temp", "온도")] + [(k, SHORT[k][0]) for k, *_ in IND]) + "</dl>"
    text = ('<div class="g-text"><h3>용어 풀이</h3>' + gloss
            + "<h3>자료를 볼 때 주의할 점</h3><ul><li>G20에는 유럽연합과 아프리카연합도 들어 있지만, 나라가 아니라 이 표에서는 뺐습니다.</li>"
            "<li>IMF 자료의 최근 연도 값에는 각 나라 통계가 확정되기 전의 추정치가 섞여 있을 수 있고, 다음 판에서 고쳐질 수 있습니다.</li>"
            + (f"<li>일부 나라는 가장 최근 값이 더 이른 연도입니다(작은 연도 표시): {html.escape(', '.join(late))}.</li>" if late else "")
            + "<li>IMF 세계경제전망은 해마다 4월과 10월에 새로 나오고, 이 페이지 숫자는 한 달에 한 번 새 자료로 바뀝니다.</li></ul>"
            "<h3>이 표를 읽는 법</h3><p><strong>온도</strong>는 다섯 숫자가 전 세계 나라들 가운데 얼마나 한쪽 끝에 있는지를 하나로 모은 것입니다. "
            "빚이 많을수록, 적자가 클수록, 경상수지 적자가 클수록, 물가가 높을수록, 외환보유액이 적을수록 높게 잡힙니다. 높다고 위험하다는 판정은 아닙니다. "
            "예를 들어 일본처럼 빚이 아주 많아도 대부분을 자기 나라 안에서 자기 나라 돈으로 빌린 경우는 같은 숫자라도 사정이 다를 수 있는데, "
            "이 표는 그런 차이까지 담지는 않습니다.</p>"
            f"<h3>온도 계산 방법</h3><p>지표마다 {year}년 값이 있는 전 세계 나라를 모아, 이 나라보다 덜 극단적인 나라가 몇 %인지를 셉니다(백분위, 0~100). "
            "다섯 지표의 백분위를 같은 무게로 평균한 값이 온도(°)입니다. 20° 미만 차가움, 40° 미만 서늘함, 60° 미만 보통, 80° 미만 따뜻함, "
            "그 이상은 뜨거움으로 부릅니다. 지표가 3개보다 적으면 온도를 내지 않습니다.</p>"
            '<p>함께 보면 좋은 페이지: <a href="https://ondo99.com/world-stock-markets/">세계 주식시장 지도</a> · '
            '<a href="https://ondo99.com/ondo-board/">온도판</a></p></div>')
    src = ('<div class="g-src"><p class="g-srch">데이터 출처</p>'
           + "".join(f'<p>{SHORT[k][0]}: <a href="{IMF_PAGE.format(ind=c) if s == "imf" else WB_PAGE.format(ind=c)}" target="_blank" rel="noopener nofollow">'
                     f'{"IMF 세계경제전망(WEO)" if s == "imf" else "세계은행 WDI"} {c}</a></p>' for k, _, _, s, c, _ in IND)
           + "<p>경제 규모(정렬용): IMF 세계경제전망(WEO) NGDPD · 선진국/신흥국: IMF 분류 · 온도 계산: ondo</p></div>")
    disc = '<p class="g-disc">이 페이지는 공개 데이터를 정리한 정보 제공용이며, 특정 나라·자산의 매수·매도를 권유하지 않습니다. 투자 판단과 책임은 본인에게 있습니다.</p>'
    return (f'<div class="g20 g-mode-list"><p class="g-kick">G20 · FISCAL TEMPERATURE</p><p class="g-sub">{year}년 값 · IMF·세계은행</p>'
            + intro + _map(rows) + ctrl + legend + table + lst + ranks_html + text + src + disc + "</div>" + SCRIPT)


def main(mode="preview"):
    data = collect()
    page_html = build_html(data)
    json.dump(data, open(os.path.join(ROOT, "lab", "fiscal_g20.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(os.path.join(ROOT, "lab", "fiscal_g20.html"), "w", encoding="utf-8").write(page_html)
    print("연도:", data["year"], "| 온도:", [(r["ko"], r.get("temp"), len(r["cells"])) for r in data["rows"]])
    if mode not in ("draft", "publish"):
        return 0
    from site_pages.upload import upsert_page, refresh_page
    page = {"slug": SLUG, "title": TITLE, "html": page_html}
    ok, msg = upsert_page(page, mode)
    if not ok and "이미 있어 건드리지 않음" in msg:
        ok, msg = refresh_page(page)
    print(("✅ " if ok else "❌ ") + msg)
    if ok:      # 12-01: 워드프레스가 지도(svg)·스크립트·data- 칸을 지우지 않았는지 올린 본문을 다시 받아 셈 → lab/fiscal_g20.wp.html
        try:
            import requests
            import blog_engine as be
            j = requests.get(f"https://public-api.wordpress.com/rest/v1.1/sites/{be.WP_SITE_ID}/posts/slug:{SLUG}",
                             headers={"Authorization": f"Bearer {be.WP_OAUTH_TOKEN}"}, params={"context": "edit", "fields": "ID,status,content,URL"},
                             timeout=30).json()
            got = j.get("content") or ""
            open(os.path.join(ROOT, "lab", "fiscal_g20.wp.html"), "w", encoding="utf-8").write(got)
            marks = ["<svg", "<script", "data-temp=", 'class="g-dot', "<details", "<button", "<select", 'class="o-term"']
            lost = [m for m in marks if page_html.count(m) != got.count(m)]
            print(f"올린 본문 대조({j.get('status')} {j.get('URL')}): " + ("지워진 것 없음" if not lost else "❌ 달라짐 " + ", ".join(f"{m} {page_html.count(m)}→{got.count(m)}" for m in lost)))
            if lost:
                return 1
        except Exception as e:
            print(f"⚠️ 올린 본문 대조 실패: {type(e).__name__}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(*(sys.argv[1:2] or ["preview"])))
