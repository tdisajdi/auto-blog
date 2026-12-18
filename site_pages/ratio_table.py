"""대형주 비율표 - 자동 갱신 페이지(IDEAS 14, 12-02 회의 1위 · 사용자 '추천사항대로 전부 가자').

  python site_pages/ratio_table.py preview   # 자료만 받아 lab/ratio_table.html·json (올리지 않음) - 깃허브 실행 site_pages=ratio-table
  python site_pages/ratio_table.py draft     # 비공개 초안 페이지로 (공개는 사용자 확인 뒤)
  python site_pages/ratio_table.py publish   # 공개(사용자 확인 뒤), 이미 공개면 숫자만 갱신

ondo/company.py가 다루는 회사(COMPANIES) 전부를 미국 상장·한국 상장 두 표로. 숫자는 모두 코드가 Yahoo Finance에서 받아 계산
(company.py의 ratios·calc_returns, guide_calcs.calc_drawdown 그대로 - 회사 글과 같은 계산). 비율만 쓰고 통화 금액은 쓰지 않는다.
판단 문구(싸다·좋다) 없음. 회사 이름은 공개된 그 회사 글로 연결(기업 글의 허브).
"""
import html
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

SLUG = "large-cap-ratio-table"
TITLE = "미국·한국 대형주 매출 증가율·영업이익률·PER 비교표"
BENCH = {"us": ("SPY", "S&P 500 ETF(SPY)"), "kr": ("069500.KS", "KODEX 200(코스피 200 ETF)")}


def _post_links():
    """공개된 회사 글 주소 {한국어 이름: 주소} - 공개 글 검색(읽기는 막히지 않음). 실패하면 빈 dict(링크 없이 표만)."""
    import requests
    from ondo.company import COMPANIES
    out = {}
    for c in COMPANIES.values():
        try:
            r = requests.get("https://ondo99.com/wp-json/wp/v2/posts",
                             params={"search": c["ko"], "per_page": 5, "_fields": "link,title"}, timeout=20)
            for p in r.json():
                t = html.unescape(p["title"]["rendered"])
                if t.startswith(c["ko"]) and "회사" in t:
                    out[c["ko"]] = p["link"]
                    break
        except Exception as e:
            print(f"⚠️ 글 주소 실패 {c['ko']}: {type(e).__name__}")
    return out


def collect():
    import yfinance as yf
    import guide_calcs as gc
    from ondo import company as co
    bench = {k: gc._hist(t, period="10y") for k, (t, _) in BENCH.items()}
    rows = []
    for tk, c in co.COMPANIES.items():
        mk = "kr" if co.is_kr(tk) else "us"
        row = {"ticker": tk, "ko": c["ko"], "market": mk}
        try:
            t = yf.Ticker(tk)
            info = t.info or {}
            fin = co.parse_financials(t.income_stmt)
            row.update(co.ratios(info, fin))
            row["cap"] = info.get("marketCap")
            h = gc._hist(tk, period="10y")
            if h is not None:
                dd = gc.calc_drawdown(h["Close"])
                row["mdd"] = dd["pct"] if dd else None
                row["vs_high"] = dd["now_vs_peak"] if dd else None
                b = bench[mk]
                row["rets"] = {y: list(v) for y, v in co.calc_returns(h["Close"], b["Close"] if b is not None else None,
                                                                         years=(1, 3, 5)).items()}
                row["asof"] = f"{h.index[-1]:%Y-%m-%d}"
                if (h.index[-1] - h.index[0]).days < 3600:      # 10년이 안 되는 회사(팔란티어·LG에너지솔루션) - 낙폭 칸에 시작 해
                    row["since"] = h.index[0].year
        except Exception as e:
            print(f"⚠️ {tk} 자료 실패: {type(e).__name__}: {e}")
        rows.append(row)
    return {"rows": rows, "links": _post_links()}


def _pct(x, d=1, sign=True):
    return "-" if x is None else (f"{x:+.{d}f}%" if sign else f"{x:.{d}f}%")


def _table(rows, mk, links):
    from ondo.media import charts
    rs = sorted([r for r in rows if r["market"] == mk], key=lambda r: -(r.get("cap") or 0))
    if not rs:
        return ""
    body = []
    bench_rets = {}
    for r in rs:
        rets = {int(k): v for k, v in (r.get("rets") or {}).items()}
        for y, v in rets.items():
            if v[1] is not None:
                bench_rets.setdefault(y, v[1])
        g = r.get("growth")
        span = r.get("growth_span", "")
        span = f" ({span[2:4]}~{span[-2:]})" if len(span) == 9 else ""
        body.append([r["ko"], (_pct(g) + span) if g is not None else "-",
                     _pct(r.get("margin"), sign=False) + (f" ({r['year']})" if r.get("margin") is not None and r.get("year") else ""),
                     f"{r['pe']:.1f}배" if r.get("pe") else "-",
                     _pct(r.get("mdd")) + (f" ({r['since']}~)" if r.get("since") and r.get("mdd") is not None else ""),
                     _pct(r.get("vs_high")),
                     _pct((rets.get(1) or [None])[0]), _pct((rets.get(3) or [None])[0]), _pct((rets.get(5) or [None])[0])])
    tk, bn = BENCH[mk]
    body.append([f"(비교) {bn}", "-", "-", "-", "-", "-"] + [_pct(bench_rets.get(y)) for y in (1, 3, 5)])
    asof = max((r.get("asof") or "" for r in rs), default="")
    note = ("매출 연평균 = 최근 4개 회계연도 첫해→마지막 해 연평균 증가(괄호는 회계연도), 영업이익률 = 마지막 회계연도 영업이익 ÷ 매출, "
            "은행·보험 같은 금융회사는 손익계산서에 영업이익 항목이 없어 영업이익률을 '-'로 둡니다. "
            "PER = Yahoo Finance 지난 12개월 이익 기준, 최대 낙폭·최고가 대비 = 최근 10년 종가(상장한 지 10년이 안 되면 괄호의 해부터), 주가 변화 - 모두 배당 반영 종가. "
            + ("한국 회사 PER은 Yahoo Finance에 없어 이 표에서 뺐습니다. " if mk == "kr" else "")
            + "회계연도가 회사마다 달라 같은 줄이라도 기간이 다를 수 있음. 시가총액 큰 순. ondo 계산, 과거 숫자일 뿐 앞으로도 같다는 보장은 없음.")
    if not any(r.get("pe") for r in rs):      # 12-02 한국 회사 PER은 Yahoo에 다 없음 → 빈 열을 빼고 안내만
        body = [b[:3] + b[4:] for b in body]
    title = ("미국 상장 대형주" if mk == "us" else "한국 상장 대형주") + (f" ({asof} 종가 기준)" if asof else "")
    head = ["회사", "매출 연평균", "영업이익률", "PER", "10년 최대 낙폭", "최고가 대비 지금", "1년 주가", "3년 주가", "5년 주가"]
    if len(body[0]) < len(head):
        head.remove("PER")
    t = charts.table_html(title, head, body, note)
    # S1 인용 줄(theme page.html): 표 상자에 이름·기준일·자료·오르내림 색 칸(주가 변화만)
    sign = ",".join(str(i) for i, h in enumerate(head) if h.endswith("년 주가"))
    t = t.replace('<div class="ondo-calc"', f'<div class="ondo-calc" data-cite-name="{html.escape(title.split(" (")[0])} 실적·PER 비교" '
                  f'data-cite-date="{html.escape(asof)}" data-cite-src="Yahoo Finance · 계산 ondo" data-cite-sign="{sign}"', 1) if asof else t
    # 회사 이름 → 그 회사 글(표는 escape된 글자라 이름 칸만 바꿈)
    for r in rs:
        if r["ko"] in links:
            cell = f'text-align:center;">{html.escape(r["ko"])}</td>'
            t = t.replace(cell, f'text-align:center;"><a href="{html.escape(links[r["ko"]])}">{html.escape(r["ko"])}</a></td>', 1)
    return t


def build_html(data):
    """자료 → 페이지 본문 HTML(인터넷 없이 시험할 수 있게 계산과 분리)."""
    rows, links = data["rows"], data.get("links", {})
    n = len(rows)
    intro = (f"<p>ondo가 다루는 미국·한국 대형주 {n}곳의 매출 증가율, 영업이익률, PER, 주가 낙폭과 기간별 주가 변화를 한 페이지에 모았습니다. "
             "숫자는 모두 코드가 공개 자료에서 받아 같은 방식으로 계산했고, 매주 새로 계산합니다. "
             "회사 이름을 누르면 그 회사의 실적과 주가 흐름을 자세히 정리한 글로 갑니다(글이 있는 회사만).</p>")
    how = ("<h3>이 표를 읽는 법</h3>"
           "<p><strong>매출 연평균</strong>은 최근 4개 회계연도 동안 매출이 해마다 평균 몇 % 늘었는지입니다. "
           "<strong>영업이익률</strong>은 매출 가운데 본업에서 남긴 이익의 비율로, 업종마다 보통 수준이 크게 다릅니다(예: 소프트웨어와 자동차). "
           "<strong>PER</strong>은 주가가 지난 12개월 주당 이익의 몇 배인지로, 이익이 일시적으로 줄거나 늘면 크게 흔들립니다.</p>"
           "<p><strong>10년 최대 낙폭</strong>은 지난 10년 중 고점에서 바닥까지 가장 크게 내린 폭이고, <strong>최고가 대비 지금</strong>은 10년 최고가에서 지금 얼마나 떨어져 있는지입니다. "
           "주가 변화의 마지막 줄은 같은 기간 시장 전체(미국은 S&P 500 ETF, 한국은 코스피 200 ETF)의 변화로, 각 회사 숫자와 나란히 볼 수 있게 넣었습니다.</p>"
           "<p>한 줄의 숫자만으로 회사를 고르거나 비교하기는 어렵습니다. 같은 업종끼리, 같은 기간끼리 볼 때 차이가 더 잘 보이고, 숫자가 크게 다른 회사는 그 회사 글에서 이유가 되는 실적 흐름을 함께 보는 편이 좋습니다.</p>")
    src = ('<div style="margin-top:30px;padding:16px;background:#f8f9fa;border-radius:6px;font-size:13px;line-height:1.7;">'
           "<strong>📌 데이터 출처</strong><br/>실적(손익계산서)·PER·가격: Yahoo Finance · 계산: ondo<br/>"
           "회계연도와 갱신 시점은 회사마다 달라, 최근 실적 발표가 표에 바로 들어오지 않을 수 있습니다.</div>")
    disc = ('<p style="margin-top:20px;font-size:12px;color:#5c6575;line-height:1.7;">이 페이지는 공개 데이터를 정리한 정보 제공용이며, '
            "특정 종목의 매수·매도를 권유하지 않습니다. 투자 판단과 책임은 본인에게 있습니다.</p>")
    related = ('<p>함께 보면 좋은 페이지: <a href="https://ondo99.com/world-stock-markets/">세계 주식시장 지도</a>'
               ' · <a href="https://ondo99.com/ondo-board/">온도판</a></p>')
    return intro + _table(rows, "us", links) + _table(rows, "kr", links) + how + related + src + disc


def main(mode="preview"):
    data = collect()
    page_html = build_html(data)
    os.makedirs(os.path.join(ROOT, "lab"), exist_ok=True)
    json.dump(data, open(os.path.join(ROOT, "lab", "ratio_table.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    open(os.path.join(ROOT, "lab", "ratio_table.html"), "w", encoding="utf-8").write(page_html)
    for r in data["rows"]:
        print(f"[ratio] {r['ko']}: 성장 {r.get('growth')} 이익률 {r.get('margin')} PER {r.get('pe')} 낙폭 {r.get('mdd')} 수익 {r.get('rets')}")
    print("[ratio] 글 연결:", data["links"])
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
