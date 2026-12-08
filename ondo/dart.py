"""금감원 전자공시(DART) 공식 API로 한국 기업 연간 실적을 원문 그대로 받아 Yahoo 숫자와 대조한다(12-08 사용자 '공시 숫자도 틀리던데').
Yahoo는 2차 자료라 연결·별도 기준, 회계연도, 갱신 시점이 공시와 어긋날 수 있다 → 같은 해가 DART에 있으면 DART 숫자를 쓴다.
키: 환경 변수 DART_API_KEY(깃허브 시크릿). 없거나 막히면 아무것도 바꾸지 않고 Yahoo 그대로(로그에 이유).
이 작업 환경은 opendart가 막혀 있어 시험은 깃허브 실행(site_pages=company-facts:005930)으로."""
import io
import json
import os
import zipfile

API = "https://opendart.fss.or.kr/api"
CACHE = os.path.expanduser("~/.cache/ondo_dart_corp.json")
TOL = 0.01          # 1% 넘게 다르면 '어긋남'으로 기록(바꾸는 것은 차이와 상관없이 DART 값)
_REV = ("매출액", "수익(매출액)", "영업수익")
_OP = ("영업이익", "영업이익(손실)")
_NET = ("당기순이익", "당기순이익(손실)")


def _key():
    return (os.environ.get("DART_API_KEY") or "").strip()


def _get(path, params, timeout=20):
    import requests
    r = requests.get(f"{API}/{path}", params={"crtfc_key": _key(), **params}, timeout=timeout)
    r.raise_for_status()
    return r


def corp_code(stock_code):
    """6자리 종목 코드 → DART 고유번호(8자리). 전체 목록은 한 번 받아 실행 동안 캐시."""
    try:
        with open(CACHE, encoding="utf-8") as f:
            m = json.load(f)
    except (OSError, ValueError):
        import xml.etree.ElementTree as ET
        z = zipfile.ZipFile(io.BytesIO(_get("corpCode.xml", {}, timeout=60).content))
        root = ET.fromstring(z.read(z.namelist()[0]))
        m = {}
        for it in root.iter("list"):
            sc = (it.findtext("stock_code") or "").strip()
            if sc:
                m[sc] = (it.findtext("corp_code") or "").strip()
        os.makedirs(os.path.dirname(CACHE), exist_ok=True)
        with open(CACHE, "w", encoding="utf-8") as f:
            json.dump(m, f)
    return m.get(stock_code)


def _amt(s):
    try:
        return float(str(s).replace(",", "").strip())
    except (TypeError, ValueError):
        return None


def parse_accounts(items):
    """fnlttSinglAcnt 응답 list → {연도: {'rev','op','net'}} (연결 CFS 먼저, 없으면 별도 OFS). 반환 (값, 기준 'CFS'|'OFS')."""
    for div in ("CFS", "OFS"):
        rows = [x for x in items if x.get("fs_div") == div and x.get("sj_div") in ("IS", "CIS", None)]
        if not rows:
            continue
        y = int(rows[0]["bsns_year"])
        out = {}
        for key, names in (("rev", _REV), ("op", _OP), ("net", _NET)):
            x = next((r for n in names for r in rows if (r.get("account_nm") or "").replace(" ", "") == n), None)
            if not x:
                continue
            for yy, col in ((y, "thstrm_amount"), (y - 1, "frmtrm_amount"), (y - 2, "bfefrmtrm_amount")):
                v = _amt(x.get(col))
                if v is not None:
                    out.setdefault(yy, {})[key] = v
        if out:
            return out, div
    return {}, None


def annual(stock_code, years):
    """원하는 회계연도들의 사업보고서 주요 계정. 한 번 부르면 3년치가 오므로 최신 해부터.
    12-08 삼성바이오로직스: 최근 보고서는 분할 때문에 지난 해 숫자를 다시 써서(2023 매출 3.69조 → 2.94조) 옛 보고서와 기준이 다름 →
    옛 보고서의 겹치는 해가 최신 보고서와 1% 넘게 다르면 거기서 멈춤(기준이 섞인 연도 비교를 막음). 반환 (값, 기준, 재작성 여부)."""
    cc = corp_code(stock_code)
    if not cc:
        return {}, None, False
    got, basis, restated = {}, None, False
    lo, y = min(years), max(years)
    for _ in range(4):                  # 최신 보고서 → 그 보고서의 가장 옛 해를 사업연도로 다시 불러 한 해를 겹치게(재작성 확인)
        r = _get("fnlttSinglAcnt.json", {"corp_code": cc, "bsns_year": str(y), "reprt_code": "11011"}).json()
        if r.get("status") != "000":
            if got:
                break           # 중간이 비면 더 옛 해를 이어 붙이지 않음
            y -= 1              # 013 = 자료 없음(아직 사업보고서 전 등)
            if y < lo:
                break
            continue
        vals, b = parse_accounts(r.get("list") or [])
        if not vals or (b and basis and b != basis):
            break               # 연결·별도가 섞이지 않게
        for yy in set(vals) & set(got):
            for k in ("rev", "op"):
                a, c = vals[yy].get(k), got[yy].get(k)
                if a is not None and c is not None and abs(a - c) > TOL * max(abs(c), 1):
                    restated = True
        if restated:
            break
        basis = basis or b
        for yy, v in vals.items():
            got.setdefault(yy, v)
        if min(got) <= lo:
            break
        y = min(got)
    return got, basis, restated


BIG = 0.20         # 20% 넘게 다르면 우리 쪽 계정 선택 실수일 수도 있어 실행 요약에 띄워 회장이 직접 봄(12-08 사용자 확인)


def report(src, code, when, name, a, b):
    print(f"🔎 {src} 대조 어긋남 {code} {when} {name}: Yahoo {a:,.0f} → 공시 {b:,.0f} (공시 값 사용)")
    if abs(a - b) > BIG * max(abs(b), 1):
        line = f"⚠️ 공시와 크게 다름(직접 확인): {src} {code} {when} {name} Yahoo {a:,.0f} → 공시 {b:,.0f}"
        print(line)
        p = os.environ.get("GITHUB_STEP_SUMMARY")
        if p:
            try:
                with open(p, "a", encoding="utf-8") as f:
                    f.write(line + "\n")
            except OSError:
                pass


def reconcile(fin, dart):
    """Yahoo fin [(연도, 매출, 영업이익, 순이익)] + DART {연도: {...}} → (새 fin, 어긋남 [(연도, 항목, yahoo, dart)], DART로 확인한 연도들, 매출 없는 연도들).
    DART에 있는 칸은 DART 값으로 바꾼다. 금융사는 공시에 '매출' 항목이 없어(순이자손익 등) 매출·영업이익은 Yahoo, 순이익만 공시 값.
    순이익 차이는 대개 기준 차이(Yahoo 지배주주 몫 vs 공시 당기순이익 전체)라 어긋남에 넣지 않는다(12-08 삼성전자 확인)."""
    out, diffs, ok, no_rev = [], [], [], []
    for y, r, op, net in fin:
        d = dart.get(y) or {}
        if d.get("op") is None and d.get("net") is None and d.get("rev") is None:
            out.append((y, r, op, net))
            continue
        if d.get("rev") is None:        # 금융사: 매출이 Yahoo면 영업이익률이 두 출처를 섞게 되므로 영업이익도 Yahoo 그대로, 순이익만 공시
            new = (y, r, op, d.get("net", net))
        else:
            new = (y, d["rev"], d.get("op", op), d.get("net", net))
        for name, a, b in (("매출", r, new[1]), ("영업이익", op, new[2])):
            if a is not None and b is not None and abs(a - b) > TOL * max(abs(b), 1):
                diffs.append((y, name, a, b))
        out.append(new)
        ok.append(y)
        if d.get("rev") is None:
            no_rev.append(y)
    return out, diffs, ok, no_rev


def check(ticker, fin):
    """한국 종목이면 DART로 대조해 (fin, 출처 설명 또는 '', 어긋남) 반환. 실패하면 Yahoo 그대로."""
    if not fin or not ticker.endswith((".KS", ".KQ")):
        return fin, "", []
    if not _key():
        print("⚠️ DART_API_KEY 없음 - 연간 실적은 Yahoo 그대로(공시 대조 못 함)")
        return fin, "", []
    code = ticker.split(".")[0]
    try:
        dart, basis, restated = annual(code, [y for y, *_ in fin])
    except Exception as e:
        print(f"⚠️ DART 받기 실패({code}): {type(e).__name__}: {e} - Yahoo 그대로")
        return fin, "", []
    new, diffs, ok, no_rev = reconcile(fin, dart)
    if not ok:
        print(f"⚠️ DART에 맞는 연도 없음({code}) - Yahoo 그대로")
        return fin, "", []
    for y, name, a, b in diffs:
        report("DART", code, f"{y}년", name, a, b)
    print(f"✅ DART 대조 {code}: {len(ok)}개 연도 공시 값 사용({'연결' if basis == 'CFS' else '별도'}), 어긋남 {len(diffs)}건")
    if not no_rev:                       # 공시로 확인 못 한 해는 다른 기준일 수 있어 빼고 확인된 해만(표의 연도 비교가 한 기준이 되게)
        new = [row for row in new if row[0] in ok]
    rest = [y for y, *_ in new if y not in ok]
    src = f"금융감독원 전자공시(DART) 사업보고서({'연결' if basis == 'CFS' else '별도'} 기준)"
    if restated:
        src += f", {max(ok)}년 보고서가 다시 쓴 지난 해 숫자 기준"
    if no_rev:
        src += ", 매출·영업이익은 Yahoo Finance(금융사는 공시에 매출 항목이 없음)"
    if rest:
        src += f", {'·'.join(map(str, rest))}년은 Yahoo Finance"
    return new, src, diffs
