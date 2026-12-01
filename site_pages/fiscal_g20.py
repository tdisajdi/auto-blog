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
TITLE = "G20 나라 재정 한눈에: 정부부채·재정수지·경상수지·물가·외환보유액"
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


def _cell(c, unit):
    """값은 크게, 10년 전 대비는 아래 작은 글씨(12-01: 한 칸에 문장을 넣으니 표가 빽빽해 읽기 어려움)."""
    if not c:
        return '<span style="color:#8a96b0;">자료 없음</span>'
    u = "%" if unit == "%" else "개월"
    out = f"<b>{c['v']:,.1f}{u}</b>"
    if c["past"] is not None:
        d = c["v"] - c["past"]
        out += f'<br/><small style="color:#5c6575;">{d:+.1f}{"%p" if unit == "%" else "개월"}</small>'
    return out


TD = "border:1px solid #ddd;padding:7px 7px;text-align:right;white-space:nowrap;"
STICKY = "position:sticky;left:0;background:#fff;z-index:1;text-align:left;"


def table(title, rows_html, header, note):
    """휴대폰은 옆으로 밀기 + 나라 칸 고정(표 규칙 11-25). charts.table_html은 글자를 그대로 이스케이프해 줄바꿈·작은 글씨를 못 넣음."""
    th = "".join(f'<th style="{TD}background:#f3f5f9;text-align:center;{STICKY if i == 0 else ""}">{h}</th>' for i, h in enumerate(header))
    body = "".join("<tr>" + "".join(f'<td style="{TD}{STICKY if i == 0 else ""}">{c}</td>' for i, c in enumerate(r)) + "</tr>"
                   for r in rows_html)
    return (f'<div class="ondo-calc" style="margin:24px 0;"><p style="font-weight:700;margin:0 0 8px;">{html.escape(title)}</p>'
            f'<div style="overflow-x:auto;"><table style="min-width:640px;width:100%;border-collapse:collapse;font-size:13.5px;line-height:1.45;">'
            f"<tr>{th}</tr>{body}</table></div>"
            f'<p style="font-size:12px;color:#8a96b0;margin-top:6px;">{html.escape(note)}</p></div>')


def build_html(data):
    """자료 → 페이지 본문 HTML(인터넷 없이 시험할 수 있게 계산과 분리)."""
    from ondo.media import charts
    year = data["year"]
    rows = data["rows"]
    trow = []
    late = []
    for i, r in enumerate(rows, 1):
        t = r.get("temp")
        name = f'<span style="color:#8a96b0;font-size:12px;">{i if t is not None else "-"}</span>&nbsp; <b>{html.escape(r["ko"])}</b>'
        temp = f"<b>{t}°</b><br/><small>{level(t)}</small>" if t is not None else "자료 부족"
        trow.append([name, temp] + [_cell(r["cells"].get(k), u) for k, _, u, _, _, _ in IND])
        old = sorted({c["year"] for c in r["cells"].values() if c["year"] < year})
        if old:
            late.append(f"{r['ko']}({', '.join(map(str, old))}년 값 포함)")
    note = (f"{year}년 값(없으면 가장 최근 연도). 값 아래 작은 숫자는 {COMPARE_YEARS}년 전({year - COMPARE_YEARS}년)과의 차이. "
            "온도는 지표마다 전 세계 나라 가운데 '한쪽 끝' 쪽으로 몇 %인지(백분위)를 평균한 ondo 계산이며, 공식 신용등급이 아님. 지표가 3개 미만이면 온도를 내지 않음.")
    head = ["나라", "온도"] + [n.replace("(", "<br/>(") for _, n, _, _, _, _ in IND]
    tbl = table(f"G20 나라 재정 온도 ({year}년)", trow, head, note)
    hot = [r for r in rows if r.get("temp") is not None][:3]
    kr = next((r for r in rows if r["iso"] == "KOR"), None)
    intro = ("<p>나라 살림이 어떤 상태인지 보여 주는 숫자 다섯 가지를 G20 19개 나라에 대해 한 표에 모았습니다. "
             "정부가 진 빚, 한 해 나라 살림의 적자·흑자, 다른 나라와 거래해 남긴 돈, 물가, 외환보유액입니다. "
             + (f"{year}년 자료로 보면 온도가 가장 높은 나라는 {', '.join(r['ko'] for r in hot)}입니다. " if hot else "")
             + (f"한국은 {kr['temp']}°({level(kr['temp'])})입니다. " if kr and kr.get("temp") is not None else "")
             + "숫자는 모두 코드가 IMF·세계은행 자료에서 받아 계산했습니다.</p>")
    how = ("<h3>이 표를 읽는 법</h3>"
           "<p><strong>정부부채</strong>는 정부가 진 빚을 그 나라 한 해 경제 규모(GDP)로 나눈 값입니다. "
           "<strong>재정수지</strong>가 마이너스면 그해 정부가 번 돈보다 쓴 돈이 많았다는 뜻입니다. "
           "<strong>경상수지</strong>는 물건·서비스를 사고팔고 해외에서 번 돈까지 합친 나라 밖 거래의 결과로, 마이너스면 나라 밖으로 나간 돈이 더 많았습니다. "
           "<strong>외환보유액</strong>은 중앙은행이 가진 달러 등 외화(금 포함)가 수입 몇 달 치인지로 나타냈습니다.</p>"
           "<p><strong>온도</strong>는 다섯 숫자가 전 세계 나라들 가운데 얼마나 한쪽 끝에 있는지를 하나로 모은 것입니다. "
           "빚이 많을수록, 적자가 클수록, 경상수지 적자가 클수록, 물가가 높을수록, 외환보유액이 적을수록 높게 잡힙니다. "
           "높다고 위험하다는 판정은 아닙니다. 예를 들어 일본처럼 빚이 아주 많아도 대부분을 자기 나라 안에서 자기 나라 돈으로 빌린 경우는 "
           "같은 숫자라도 사정이 다를 수 있는데, 이 표는 그런 차이까지 담지는 않습니다.</p>")
    method = ("<h3>온도 계산 방법</h3>"
              f"<p>지표마다 {year}년 값이 있는 전 세계 나라를 모아, 이 나라보다 덜 극단적인 나라가 몇 %인지를 셉니다(백분위, 0~100). "
              "다섯 지표의 백분위를 같은 무게로 평균한 값이 온도(°)입니다. 20° 미만 차가움, 40° 미만 서늘함, 60° 미만 보통, 80° 미만 따뜻함, "
              "그 이상은 뜨거움으로 부릅니다. 지표가 3개보다 적으면 온도를 내지 않습니다.</p>")
    warn = ("<h3>자료를 볼 때 주의할 점</h3><ul>"
            "<li>G20에는 유럽연합과 아프리카연합도 들어 있지만, 나라가 아니라 이 표에서는 뺐습니다.</li>"
            "<li>IMF 자료의 최근 연도 값에는 각 나라 통계가 확정되기 전의 추정치가 섞여 있을 수 있고, 다음 판에서 고쳐질 수 있습니다.</li>"
            + (f"<li>일부 나라는 가장 최근 값이 더 이른 연도입니다: {html.escape(', '.join(late))}.</li>" if late else "")
            + "</ul>")
    src = ('<div style="margin-top:30px;padding:16px;background:#f8f9fa;border-radius:6px;font-size:13px;line-height:1.7;">'
           "<strong>데이터 출처</strong><br/>"
           + "".join(f'{html.escape(n)}: <a href="{IMF_PAGE.format(ind=c) if s == "imf" else WB_PAGE.format(ind=c)}" target="_blank" '
                     f'rel="noopener nofollow">{"IMF 세계경제전망(WEO)" if s == "imf" else "세계은행 WDI"} {c}</a><br/>'
                     for _, n, _, s, c, _ in IND)
           + "온도 계산: ondo</div>")
    disc = ('<p style="margin-top:20px;font-size:12px;color:#5c6575;line-height:1.7;">이 페이지는 공개 데이터를 정리한 정보 제공용이며, '
            "특정 나라·자산의 매수·매도를 권유하지 않습니다. 투자 판단과 책임은 본인에게 있습니다.</p>")
    return intro + tbl + warn + how + method + src + disc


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
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(*(sys.argv[1:2] or ["preview"])))
