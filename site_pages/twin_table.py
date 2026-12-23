"""같은 지수 국내 ETF 비교표(IDEAS 5 '쌍둥이 비교표') - 지수마다 페이지 하나, 매주 자동 갱신. 판단 문구(싸다·좋다·추천) 없음.
12-09 회의: 만들기는 신청(12-11) 뒤, 공개는 다음 회의에서 사용자 확인 뒤. 지금은 자료·초안까지.

  python site_pages/twin_table.py preview   # 자료만 받아 lab/twin_table.json·html (올리지 않음) - 깃허브 실행 site_pages=twin-table
  python site_pages/twin_table.py draft     # 지수마다 비공개 초안 페이지
  python site_pages/twin_table.py publish   # 공개(사용자 확인 뒤), 이미 공개면 숫자만 갱신

자료(코드가 받아 계산, 손으로 적은 숫자 없음):
- 상품 목록·현재가·NAV·3개월 수익률·거래대금·순자산: KRX 공개 ETF 목록(FinanceDataReader 'ETF/KR')
- 총보수: 네이버 증권 종목 자료(ondo/etf/universe._naver_kr_info - 글 쓰기와 같은 길)
묶음은 universe._classify_kr_etf(이름 규칙) 그대로. 이름에 (H)가 있으면 환헤지로 따로 나눔.
"""
import html
import json
import os
import re
import sys
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

# 페이지로 만들 지수 묶음(검색이 많은 순서, 상품이 2개 이상일 때만) - (묶음 이름, 주소, 제목에 쓸 이름)
PAGES = [("S&P500", "sp500-etf-compare", "S&P500"), ("나스닥100", "nasdaq100-etf-compare", "나스닥100"),
         ("미국 배당다우존스", "us-dividend-dowjones-etf-compare", "미국배당다우존스"), ("코스피200", "kospi200-etf-compare", "코스피200")]
MIN_AMOUNT = 100_000_000     # 하루 거래대금 1억 원 미만은 표에서 뺌(거의 거래되지 않는 상품 - 페이지에 밝힘)


def _num(x):
    try:
        v = float(str(x).replace(",", "").replace("%", "").strip())
        return v if v == v else None
    except (TypeError, ValueError):
        return None


def _fee(info):
    v = info.get("펀드보수") or info.get("총보수")
    m = re.search(r"(\d+(?:\.\d+)?)\s*%", str(v or ""))
    return float(m.group(1)) if m else None


def collect():
    import FinanceDataReader as fdr
    from ondo.etf.universe import _classify_kr_etf, _naver_kr_info
    df = fdr.StockListing("ETF/KR")
    print("KRX ETF 목록 칸:", list(df.columns), "| 상품 수", len(df))
    groups = {g: [] for g, _, _ in PAGES}
    for _, r in df.iterrows():
        name = str(r.get("Name") or "")
        meta = _classify_kr_etf(name, r.get("Category"))
        if not meta or meta[1] not in groups:
            continue
        amount = _num(r.get("Amount"))
        if amount is not None and amount < 1e6:      # 칸 단위가 백만 원이면 원으로(목록 버전에 따라 다름 - 실행 기록으로 확인)
            amount *= 1e6
        groups[meta[1]].append({"code": str(r.get("Symbol")).zfill(6), "name": name, "price": _num(r.get("Price")), "nav": _num(r.get("NAV")),
                                "r3m": _num(r.get("EarningRate")), "amount": amount, "marcap": _num(r.get("MarCap"))})
    for g, rows in groups.items():
        for x in rows:
            if (x["amount"] or 0) >= MIN_AMOUNT:
                info = _naver_kr_info(x["code"])
                x["fee"], x["index"] = _fee(info), info.get("기초지수")
    return {"groups": groups, "fetched": datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")}


def _issuer(name):
    return name.split()[0] if name else ""


def _won(v):
    if v is None:
        return "-"
    if v >= 1e12:
        return f"{v / 1e12:,.1f}조 원"
    if v >= 1e8:
        return f"{v / 1e8:,.0f}억 원"
    return f"{v / 1e4:,.0f}만 원"


def _marcap(v):
    # KRX 목록 순자산(시가총액) 칸은 억 원 단위로 오는 판이 있음 - 1조(=1e4억)보다 작게 오면 억 원으로 봄
    if v is None:
        return None
    return v * 1e8 if v < 1e7 else v


# 12-11 첫 실행: 이름 규칙 묶음에 섹터·채권혼합·배당귀족·동일가중·액티브가 섞임(S&P500 28개 중 절반) → 쌍둥이 = 네이버 기초지수가
# 정확히 같은 상품만. 액티브·혼합·선물은 기초지수 이름이 같아도 운용이 달라 뺌. 새 상품이 늘어도 지수 이름으로 걸러져 버팀.
CORE = {"S&P500": "s&p500", "나스닥100": "nasdaq100", "미국 배당다우존스": "dowjonesusdividend100", "코스피200": "코스피200"}
_NOT_TWIN = re.compile(r"액티브|혼합|선물|레버리지|인버스|커버드콜")


def core_index(t):
    t = re.sub(r"total return|price return|tr지수|index|지수|\(usd\)|\bpr\b|\btr\b", "", str(t or "").lower())
    return re.sub(r"[^0-9a-z&가-힣]", "", t)


def is_twin(x, group):
    return core_index(x.get("index")) == CORE.get(group) and not _NOT_TWIN.search(x["name"])


def rows_for(c, group):
    rows = [dict(x, hedged="(H)" in x["name"], tr=bool(re.search(r"TR(\b|$)", x["name"])), marcap_won=_marcap(x.get("marcap")))
            for x in c["groups"].get(group, []) if (x.get("amount") or 0) >= MIN_AMOUNT and is_twin(x, group)]
    for x in rows:
        x["gap"] = round((x["price"] / x["nav"] - 1) * 100, 2) if x.get("price") and x.get("nav") else None
        x["fee_won"] = round(10_000_000 * x["fee"] / 100) if x.get("fee") is not None else None
    return sorted(rows, key=lambda x: -(x["marcap_won"] or 0))


def _fmt(v, f):
    return "-" if v is None else f.format(v)


def _table(rows, cite=""):
    head = "<tr><th>상품</th><th>총보수(연)</th><th>1,000만 원 1년 보수</th><th>순자산</th><th>하루 거래대금</th><th>괴리율</th><th>3개월 수익률</th></tr>"
    trs = []
    for x in rows:
        tag = ' <small class="tw-tag">TR</small>' if x["tr"] else ""
        cells = [_fmt(x.get("fee"), "{:.4g}%"), _fmt(x.get("fee_won"), "{:,}원"), _won(x["marcap_won"]), _won(x["amount"]),
                 _fmt(x.get("gap"), "{:+.2f}%"), _fmt(x.get("r3m"), "{:+.2f}%")]
        trs.append(f'<tr><th>{html.escape(x["name"])}{tag}<br><small>{x["code"]}</small></th>' + "".join(f"<td>{v}</td>" for v in cells) + "</tr>")
    return f'<div class="g-tablewrap"{cite}><table class="g-table"><thead>{head}</thead><tbody>{"".join(trs)}</tbody></table></div>'


def build_html(c, group, label):
    rows = rows_for(c, group)
    plain, hedged = [x for x in rows if not x["hedged"]], [x for x in rows if x["hedged"]]
    asof = c["fetched"][:10].replace("-", ".")
    fees = [x["fee"] for x in rows if x.get("fee") is not None]
    intro = (f"<p>{label} 지수를 그대로 따르는 국내 상장 ETF {len(rows)}개를 한 표에 모았습니다(하루 거래대금 1억 원 이상, 액티브·채권혼합·선물형은 뺌). "
             "같은 지수를 따르면 가격이 거의 같이 움직이므로, 상품을 가르는 것은 대부분 보수·규모·거래량·괴리율 같은 숫자입니다. "
             + (f"총보수는 연 {min(fees):.4g}%에서 {max(fees):.4g}%까지이며, 1,000만 원을 1년 두면 보수 차이는 약 "
                f"{round(10_000_000 * (max(fees) - min(fees)) / 100):,}원입니다. " if len(fees) >= 2 else "")
             + f"숫자는 {asof} 기준이며 매주 새로 바뀝니다.</p>")
    iso = c["fetched"][:10]
    def cite(h):   # S1 인용 줄(theme page.html) - sign 6 = 3개월 수익률 칸만 오르내림 색
        nm = html.escape(label + " ETF 비교" + (" - " + h if h else ""))
        return f' data-cite-name="{nm}" data-cite-date="{iso}" data-cite-src="KRX·네이버 증권" data-cite-sign="6"'
    parts = ['<div class="tw">', f'<p class="g-sub">{asof} 기준 · KRX·네이버 증권</p>', intro]
    if plain:
        parts += ["<h2>환율 영향을 받는 상품(환노출)</h2>" if hedged else "<h2>비교표</h2>", _table(plain, cite("환율 영향을 받는 상품" if hedged else ""))]
    if hedged:
        parts += ["<h2>환율 영향을 줄인 상품(환헤지, 이름에 H)</h2>",
                  "<p>환헤지 상품은 달러 가치가 오르거나 내릴 때의 영향을 줄이는 대신 헤지 비용이 들어, 위 표의 상품과 수익률이 다르게 나옵니다. 두 표의 숫자를 바로 견주지 마세요.</p>",
                  _table(hedged, cite("환율 영향을 줄인 상품"))]
    parts.append('<div class="g-text"><h3>용어 풀이</h3><dl class="g-gloss">'
                 "<dt>총보수(연)</dt><dd>운용사·판매사·수탁사 보수를 합한 1년 비용 비율. 자산에서 매일 조금씩 빠지며, 이 비율 밖의 기타 비용·매매 비용은 들어 있지 않습니다.</dd>"
                 "<dt>괴리율</dt><dd>시장 가격이 ETF가 실제로 가진 자산 가치(NAV)보다 얼마나 높거나 낮은지. 0에 가까울수록 제값에 거래된다는 뜻이며, 해외 지수 상품은 시차 때문에 날마다 오르내릴 수 있습니다.</dd>"
                 "<dt>하루 거래대금</dt><dd>전 거래일에 사고판 금액. 거래가 많은 상품일수록 원하는 가격에 사고팔기 쉬운 편입니다.</dd>"
                 + ("<dt>TR</dt><dd>분배금을 나눠 주지 않고 자동으로 다시 투자하는 상품. 분배금을 받는 상품과 3개월 수익률을 견줄 때는 분배 시점 차이가 섞입니다.</dd>"
                    if any(x["tr"] for x in rows) else "") + "</dl>"
                 "<h3>표를 볼 때 주의할 점</h3><ul><li>3개월 수익률 차이에는 보수 말고도 분배금 지급 시점, 환헤지 여부, 운용 방식 차이가 섞여 있습니다.</li>"
                 "<li>하루 거래대금이 1억 원 미만인 상품은 표에서 뺐습니다.</li>"
                 '<li>같은 지수를 따르는 국내 상장 ETF끼리는 세금 계산 방식과 쓸 수 있는 계좌가 같아, 세금은 이 표의 상품을 가르는 기준이 아닙니다. 숫자는 <a href="https://ondo99.com/tax-account-numbers/">세금·계좌 숫자 한 장</a>에서 볼 수 있습니다.</li></ul></div>')
    parts.append('<div class="g-src"><p class="g-srch">데이터 출처</p><p>상품 목록·가격·NAV·3개월 수익률·거래대금·순자산: 한국거래소(KRX) 공개 ETF 목록 · 총보수: 네이버 증권 종목 정보 · 계산: ondo</p></div>')
    parts.append('<p class="g-disc">이 페이지는 공개 데이터를 정리한 정보 제공용이며, 특정 상품의 매수·매도를 권유하지 않습니다. 투자 판단과 책임은 본인에게 있습니다.</p></div>')
    return "".join(parts)


def main(mode="preview"):
    if mode == "local":
        c = json.load(open(os.path.join(ROOT, "lab", "twin_table.json"), encoding="utf-8"))
    else:
        c = collect()
        json.dump(c, open(os.path.join(ROOT, "lab", "twin_table.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    out, ok_all = [], True
    only = mode[8:] if mode.startswith("publish-") else ""   # 12-11 하루 1쪽씩: publish-sp500 → 그 페이지만 공개
    if only:
        mode = "publish"
    for group, slug, label in PAGES:
        if only and not slug.startswith(only):
            continue
        rows = rows_for(c, group)
        print(f"{group}: 상품 {len(c['groups'].get(group, []))}개 중 표 {len(rows)}개 | 보수 있음 {sum(1 for x in rows if x.get('fee') is not None)}")
        if len(rows) < 2:
            continue
        h = build_html(c, group, label)
        out.append(f"<!-- {slug} -->\n{h}")
        if mode in ("draft", "publish"):
            from site_pages.upload import upsert_page, refresh_page
            # 12-23: 개수를 제목에 넣으면 매주 표만 바뀌어 어긋남(S&P500 제목 12개·본문 9개) → 제목엔 개수 없음
            page = {"slug": slug, "title": f"{label} ETF 비교: 국내 상장 ETF 총보수·거래대금·괴리율", "html": h, "retitle": True}
            ok, msg = upsert_page(page, mode)
            if not ok and "이미 있어 건드리지 않음" in msg:
                ok, msg = refresh_page(page)
            print(("✅ " if ok else "❌ ") + msg)
            ok_all &= ok
    open(os.path.join(ROOT, "lab", "twin_table.html"), "w", encoding="utf-8").write("\n".join(out))
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main(*(sys.argv[1:2] or ["preview"])))
