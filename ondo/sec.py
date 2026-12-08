"""미국 증권거래위원회(SEC) 공시(EDGAR XBRL) 원문으로 미국 기업 연간 실적을 대조한다(12-08, ondo/dart.py의 미국판).
SEC는 자동 접속에 연락처를 요구 → User-Agent에 시크릿 SEC_CONTACT_EMAIL(저장소가 공개라 코드에 안 적음). 없으면 Yahoo 그대로.
연간 = 10-K(외국 회사 20-F 중 US GAAP·달러만) 중 기간이 1년인 값, 같은 기간이 여러 번 실리면 가장 늦게 낸 값(재작성 반영).
이 작업 환경은 SEC가 막혀 있어 시험은 깃허브 실행(site_pages=company-facts:AAPL)으로."""
import os
from datetime import date

from ondo import dart     # reconcile·TOL 같이 씀

_REV = ("Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "RevenueFromContractWithCustomerIncludingAssessedTax",
        "SalesRevenueNet", "RevenuesNetOfInterestExpense")
_OP = ("OperatingIncomeLoss",)
_NET = ("NetIncomeLoss",)


def _ua():
    m = (os.environ.get("SEC_CONTACT_EMAIL") or "").strip()
    return f"ondo-data-check {m}" if m else ""


def _get(url):
    import requests
    r = requests.get(url, headers={"User-Agent": _ua(), "Accept-Encoding": "gzip, deflate"}, timeout=30)
    r.raise_for_status()
    return r.json()


_CIK = {}


def cik(ticker):
    if not _CIK:
        for v in _get("https://www.sec.gov/files/company_tickers.json").values():
            _CIK[v["ticker"].upper()] = int(v["cik_str"])
    return _CIK.get(ticker.upper().replace(".", "-"))


def _year_rows(units):
    """한 계정의 USD 값들 → {회계연도 말 연도: 값} (1년 기간, 10-K/20-F, 같은 기간은 가장 늦게 낸 것)."""
    best = {}
    for x in units:
        if x.get("form") not in ("10-K", "10-K/A", "20-F", "20-F/A") or not x.get("start") or not x.get("end"):
            continue
        d = (date.fromisoformat(x["end"]) - date.fromisoformat(x["start"])).days
        if not 350 <= d <= 380:
            continue
        k = x["end"]
        if k not in best or x.get("filed", "") > best[k].get("filed", ""):
            best[k] = x
    return {int(k[:4]): float(v["val"]) for k, v in best.items()}


def parse_facts(facts):
    """companyfacts JSON → {연도: {'rev','op','net'}} (US GAAP 달러만). 매출 계정은 해마다 앞 순서부터(2018 전후 계정 이름이 바뀜)."""
    g = (facts or {}).get("facts", {}).get("us-gaap", {})
    out = {}
    for key, names in (("rev", _REV), ("op", _OP), ("net", _NET)):
        for n in names:
            usd = g.get(n, {}).get("units", {}).get("USD")
            if not usd:
                continue
            for y, v in _year_rows(usd).items():
                out.setdefault(y, {}).setdefault(key, v)
    return out


def check(ticker, fin):
    """미국 종목이면 SEC로 대조해 (fin, 출처 설명 또는 '', 어긋남). 실패하면 Yahoo 그대로."""
    if not fin or ticker.endswith((".KS", ".KQ")) or "." in ticker.replace("-", ""):
        return fin, "", []
    if not _ua():
        print("⚠️ SEC_CONTACT_EMAIL 없음 - 연간 실적은 Yahoo 그대로(SEC 대조 못 함)")
        return fin, "", []
    try:
        c = cik(ticker)
        if not c:
            print(f"⚠️ SEC 회사 번호 없음({ticker}) - Yahoo 그대로")
            return fin, "", []
        sec = parse_facts(_get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{c:010d}.json"))
    except Exception as e:
        print(f"⚠️ SEC 받기 실패({ticker}): {type(e).__name__}: {e} - Yahoo 그대로")
        return fin, "", []
    new, diffs, ok, no_rev = dart.reconcile(fin, sec)
    for y, *_ in fin:          # 순이익은 SEC도 지배주주 몫(NetIncomeLoss)이라 Yahoo와 같은 기준 → 어긋남에 넣음
        a = next((r[3] for r in fin if r[0] == y), None)
        b = (sec.get(y) or {}).get("net")
        if y in ok and a is not None and b is not None and abs(a - b) > dart.TOL * max(abs(b), 1):
            diffs.append((y, "순이익", a, b))
    if not ok:
        print(f"⚠️ SEC에 맞는 연도 없음({ticker}, 외국 회사 IFRS 등) - Yahoo 그대로")
        return fin, "", []
    for y, name, a, b in diffs:
        print(f"🔎 SEC 대조 어긋남 {ticker} {y}년 {name}: Yahoo {a:,.0f} → 공시 {b:,.0f} (공시 값 사용)")
    print(f"✅ SEC 대조 {ticker}: {len(ok)}개 연도 공시 값 사용, 어긋남 {len(diffs)}건")
    if not no_rev:
        new = [row for row in new if row[0] in ok]
    rest = [y for y, *_ in new if y not in ok]
    src = "미국 증권거래위원회(SEC) 연간 공시(10-K)"
    if no_rev:
        src += ", 매출·영업이익은 Yahoo Finance(공시에 같은 항목이 없음)"
    if rest:
        src += f", {'·'.join(map(str, rest))}년은 Yahoo Finance"
    return new, src, diffs
