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
_FACTS = {}


def facts_for(ticker):
    """companyfacts는 한 실행에서 회사당 한 번만 받음(연간·분기 대조가 같이 씀)."""
    if ticker not in _FACTS:
        c = cik(ticker)
        _FACTS[ticker] = _get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{c:010d}.json") if c else None
    return _FACTS[ticker]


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


_IFRS = {"rev": ("Revenue", "RevenueFromContractsWithCustomers"), "op": ("ProfitLossFromOperatingActivities",),
         "net": ("ProfitLossAttributableToOwnersOfParent",)}


def parse_facts(facts, ref=None):
    """companyfacts JSON → {연도: {'rev','op','net'}}. US GAAP 달러 먼저, 없으면 IFRS(20-F 외국 회사: TSMC 등, 12-08).
    IFRS는 통화가 회사마다 달라(TWD·JPY·DKK) Yahoo 최근 매출(ref)과 크기가 맞는(0.5~2배) 통화를 고름. 매출 계정은 해마다 앞 순서부터."""
    tax = (facts or {}).get("facts", {})
    g = tax.get("us-gaap", {})
    out = {}
    for key, names in (("rev", _REV), ("op", _OP), ("net", _NET)):
        for n in names:
            usd = g.get(n, {}).get("units", {}).get("USD")
            if not usd:
                continue
            for y, v in _year_rows(usd).items():
                out.setdefault(y, {}).setdefault(key, v)
    if out.get(max(out), {}).get("rev") if out else False:
        return out
    fi = tax.get("ifrs-full", {})
    unit = None
    for n in _IFRS["rev"]:
        for u, rows in (fi.get(n, {}).get("units") or {}).items():
            yr = _year_rows(rows)
            if yr and ref and 0.5 <= yr[max(yr)] / ref <= 2:
                unit = u
                break
        if unit:
            break
    if not unit:
        return out
    out = {}
    for key, names in _IFRS.items():
        for n in names:
            rows = (fi.get(n, {}).get("units") or {}).get(unit)
            if rows:
                for y, v in _year_rows(rows).items():
                    out.setdefault(y, {}).setdefault(key, v)
    out["_unit"] = unit
    return out


def check(ticker, fin):
    """미국 종목이면 SEC로 대조해 (fin, 출처 설명 또는 '', 어긋남). 실패하면 Yahoo 그대로."""
    if not fin or ticker.endswith((".KS", ".KQ")) or "." in ticker.replace("-", ""):
        return fin, "", []
    if not _ua():
        print("⚠️ SEC_CONTACT_EMAIL 없음 - 연간 실적은 Yahoo 그대로(SEC 대조 못 함)")
        return fin, "", []
    try:
        f = facts_for(ticker)
        if not f:
            print(f"⚠️ SEC 회사 번호 없음({ticker}) - Yahoo 그대로")
            return fin, "", []
        sec = parse_facts(f, ref=fin[-1][1])
        unit = sec.pop("_unit", "USD")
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
        dart.report("SEC", ticker, f"{y}년", name, a, b)
    print(f"✅ SEC 대조 {ticker}: {len(ok)}개 연도 공시 값 사용, 어긋남 {len(diffs)}건")
    if not no_rev:
        new = [row for row in new if row[0] in ok]
    rest = [y for y, *_ in new if y not in ok]
    src = "미국 증권거래위원회(SEC) 연간 공시(10-K)" if unit == "USD" else f"미국 증권거래위원회(SEC)에 낸 연간 보고서(20-F, 국제회계기준, {unit})"
    if no_rev:
        src += ", 매출·영업이익은 Yahoo Finance(공시에 같은 항목이 없음)"
    if rest:
        src += f", {'·'.join(map(str, rest))}년은 Yahoo Finance"
    return new, src, diffs


def parse_quarter_facts(facts):
    """companyfacts → {분기 말일 'YYYY-MM-DD': {'rev','op'}}. 3개월 값(10-Q·10-K, 같은 기간은 가장 늦게 낸 것)이 없으면
    4분기 = 1년 값 - 같은 해 시작 9개월 누적(10-K에는 4분기만 따로 안 실리는 회사가 많음)."""
    g = (facts or {}).get("facts", {}).get("us-gaap", {})
    out = {}
    for key, names in (("rev", _REV), ("op", _OP)):
        for n in names:
            usd = g.get(n, {}).get("units", {}).get("USD")
            if not usd:
                continue
            q, yr, ytd9 = {}, {}, {}
            for x in usd:
                if x.get("form") not in ("10-Q", "10-Q/A", "10-K", "10-K/A") or not x.get("start") or not x.get("end"):
                    continue
                d = (date.fromisoformat(x["end"]) - date.fromisoformat(x["start"])).days
                bucket = q if 80 <= d <= 100 else yr if 350 <= d <= 380 else ytd9 if 260 <= d <= 285 else None
                if bucket is None:
                    continue
                k = (x["start"], x["end"])
                if k not in bucket or x.get("filed", "") > bucket[k].get("filed", ""):
                    bucket[k] = x
            vals = {e: float(v["val"]) for (st, e), v in q.items()}
            for (st, e), v in yr.items():
                if e in vals:
                    continue
                nine = next((w for (s9, e9), w in ytd9.items() if s9 == st), None)
                if nine:
                    vals[e] = float(v["val"]) - float(nine["val"])
            for e, v in vals.items():
                out.setdefault(e, {}).setdefault(key, v)
    return out


def check_quarters(ticker, quarters):
    """Yahoo 분기 [(말일 Timestamp, 매출, 영업이익)] → SEC 값으로(말일 ±7일 맞춤). 반환 (분기, 출처 설명 또는 '')."""
    if not quarters or ticker.endswith((".KS", ".KQ")) or "." in ticker.replace("-", "") or not _ua():
        return quarters, ""
    try:
        f = facts_for(ticker)
        sq = parse_quarter_facts(f) if f else {}
    except Exception as e:
        print(f"⚠️ SEC 분기 받기 실패({ticker}): {type(e).__name__}: {e} - Yahoo 그대로")
        return quarters, ""
    ends = {date.fromisoformat(k): v for k, v in sq.items()}
    out, ok = [], 0
    for end, r, op in quarters:
        e = end.date() if hasattr(end, "date") else end
        m = next((v for k, v in ends.items() if abs((k - e).days) <= 7 and v.get("rev") is not None), None)
        if not m:
            out.append((end, r, op))
            continue
        nr, nop = m["rev"], m.get("op", op)
        for name, a, b in (("매출", r, nr), ("영업이익", op, nop)):
            if a is not None and b is not None and abs(a - b) > dart.TOL * max(abs(b), 1):
                dart.report("SEC", ticker, f"{e:%Y-%m} 분기", name, a, b)
        out.append((end, nr, nop))
        ok += 1
    if not ok:
        return quarters, ""
    print(f"✅ SEC 분기 대조 {ticker}: {ok}/{len(quarters)}개 분기 공시 값 사용")
    return out, "미국 증권거래위원회(SEC) 분기·연간 공시(10-Q·10-K, 4분기는 연간에서 1~3분기 누적을 뺀 값)" + ("" if ok == len(quarters) else ", 일부 분기는 Yahoo Finance")
