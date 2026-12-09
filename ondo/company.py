"""기업 소개 글(2026-11-20 사용자 요청 - 백로그 85, lab/THINKING 11-20 '개별 종목 글').

구조(사용자 결정): ① 기업 소개 글 = 어떤 회사인지·규모·주요 사업·숫자(최대 낙폭·배당·이 회사를 담은 ETF와 비중).
제품·기술·발표 소식은 이 글에 쓰지 않고 신기술·특허 분야 글(③)에서 따로 자세히 - ③ 글 링크는 나중에 이 글 아래 목록으로 붙는다.
쓰지 않는 것: 목표주가·실적 전망·증권사 의견·최근 뉴스(작가가 자료 밖 숫자를 지어낼 위험 + 상록이 아님).
진입: python etf_auto.py --topic COMPANY:AAPL  (etf_auto가 run_company로 넘김)
자료: Yahoo Finance(회사 정보·재무·가격·배당·ETF 상위 보유 종목). 국내 ETF 보유 종목은 Yahoo에 없어 etf_auto의 네이버 수집을 씀.
"""
import re

COMPANIES = {
    # etfs: 이 회사를 상위에 담은 대표 ETF(보유 비중은 실행 때 자료로 확인 - 상위 10위 밖이면 표에서 빠짐)
    "AAPL": {"ko": "애플", "en": "Apple", "etfs": ["SPY", "QQQ", "XLK"], "seed": "애플 주식", "peers": [("MSFT", "마이크로소프트"), ("GOOGL", "알파벳")]},
    "MSFT": {"ko": "마이크로소프트", "en": "Microsoft", "etfs": ["SPY", "QQQ", "XLK"], "seed": "마이크로소프트 주식", "peers": [("AAPL", "애플"), ("GOOGL", "알파벳"), ("AMZN", "아마존")]},
    "NVDA": {"ko": "엔비디아", "en": "NVIDIA", "etfs": ["SPY", "QQQ", "SMH"], "seed": "엔비디아 주식", "peers": [("AVGO", "브로드컴"), ("TSM", "TSMC")]},
    "005930.KS": {"ko": "삼성전자", "en": "Samsung Electronics", "etfs": ["069500.KS", "091160.KS"], "seed": "삼성전자 주식", "peers": [("000660.KS", "SK하이닉스"), ("MU", "마이크론")]},
    # 11-21 사용자 '주식시장 큰 곳 알아보자' - 서학개미 보관금액 상위(예탁결제원 11-18: 테슬라·엔비디아·팔란티어·애플·알파벳·
    # 아이온큐·MS 순)와 시가총액 상위(11월 애플·엔비디아·MS·알파벳·아마존·브로드컴·TSMC·일라이 릴리·버크셔·SK하이닉스)를 합침
    "TSLA": {"ko": "테슬라", "en": "Tesla", "etfs": ["SPY", "QQQ", "XLY"], "seed": "테슬라 주식", "peers": [("TM", "도요타"), ("GM", "제너럴 모터스")]},
    "GOOGL": {"ko": "알파벳", "en": "Alphabet", "etfs": ["SPY", "QQQ", "XLC"], "seed": "구글 주식", "peers": [("META", "메타"), ("MSFT", "마이크로소프트")]},
    "AMZN": {"ko": "아마존", "en": "Amazon", "etfs": ["SPY", "QQQ", "XLY"], "seed": "아마존 주식", "peers": [("MSFT", "마이크로소프트"), ("WMT", "월마트")]},
    "META": {"ko": "메타", "en": "Meta Platforms", "etfs": ["SPY", "QQQ", "XLC"], "seed": "메타 주식", "peers": [("GOOGL", "알파벳"), ("SNAP", "스냅")]},
    "AVGO": {"ko": "브로드컴", "en": "Broadcom", "etfs": ["SPY", "QQQ", "SMH"], "seed": "브로드컴 주식", "peers": [("NVDA", "엔비디아"), ("QCOM", "퀄컴")]},
    "PLTR": {"ko": "팔란티어", "en": "Palantir", "etfs": ["SPY", "QQQ", "XLK"], "seed": "팔란티어 주식", "peers": [("SNOW", "스노우플레이크"), ("MSFT", "마이크로소프트")]},
    "TSM": {"ko": "TSMC", "en": "TSMC", "etfs": ["SMH", "SOXX"], "seed": "TSMC 주식", "peers": [("INTC", "인텔"), ("005930.KS", "삼성전자")]},
    "LLY": {"ko": "일라이 릴리", "en": "Eli Lilly", "etfs": ["SPY", "XLV"], "seed": "일라이릴리 주식", "peers": [("NVO", "노보 노디스크"), ("MRK", "머크")]},
    "BRK-B": {"ko": "버크셔 해서웨이", "en": "Berkshire Hathaway", "etfs": ["SPY", "XLF"], "seed": "버크셔 해서웨이 주식"},
    "JPM": {"ko": "JP모건", "en": "JPMorgan Chase", "etfs": ["SPY", "XLF"], "seed": "JP모건 주식", "peers": [("BAC", "뱅크오브아메리카"), ("WFC", "웰스파고")]},
    # 한국: 'ko'는 네이버 금융 보유 종목 표의 이름과 같아야 비중을 찾음(NAVER는 영문 표기)
    "000660.KS": {"ko": "SK하이닉스", "en": "SK hynix", "etfs": ["069500.KS", "091160.KS"], "seed": "SK하이닉스 주식", "peers": [("005930.KS", "삼성전자"), ("MU", "마이크론")]},
    "005380.KS": {"ko": "현대차", "en": "Hyundai Motor", "etfs": ["069500.KS", "091180.KS"], "seed": "현대차 주식", "peers": [("000270.KS", "기아"), ("TM", "도요타")]},
    "000270.KS": {"ko": "기아", "en": "Kia", "etfs": ["069500.KS", "091180.KS"], "seed": "기아 주식", "peers": [("005380.KS", "현대차"), ("TM", "도요타")]},
    "373220.KS": {"ko": "LG에너지솔루션", "en": "LG Energy Solution", "etfs": ["069500.KS", "305720.KS"], "seed": "LG에너지솔루션 주식", "peers": [("006400.KS", "삼성SDI")]},
    "207940.KS": {"ko": "삼성바이오로직스", "en": "Samsung Biologics", "etfs": ["069500.KS", "244580.KS"], "seed": "삼성바이오로직스 주식", "peers": [("068270.KS", "셀트리온")]},
    "105560.KS": {"ko": "KB금융", "en": "KB Financial Group", "etfs": ["069500.KS", "091170.KS"], "seed": "KB금융 주식", "peers": [("055550.KS", "신한지주")]},
    "035420.KS": {"ko": "NAVER", "en": "NAVER", "etfs": ["069500.KS"], "seed": "네이버 주식", "peers": [("035720.KS", "카카오")]},
}

EMPTY = (None, "", "N/A", "nan")


def country_tag(ticker):
    """11-21 나라 태그(백로그 95): 본사 나라. 국내 상장은 한국, TSMC는 대만(미국 상장이지만 대만 회사), 나머지 미국."""
    if ticker.endswith(".KS") or ticker.isdigit():
        return "한국"
    return {"TSM": "대만"}.get(ticker, "미국")


def eun(word):
    """조사 은/는(11-21: '엔비디아은'·'테슬라은'이 표 제목에 나옴). 끝 글자에 받침이 있으면 '은'. 영문 끝(TSMC·NAVER)은 '는'."""
    ch = (word or "").strip()[-1:]
    if "가" <= ch <= "힣":
        return word + ("은" if (ord(ch) - 0xAC00) % 28 else "는")
    return word + ("은" if ch in "LMNlmn013678" else "는")
PAST_NOTE = "과거 자료로 계산한 값일 뿐 앞으로도 같다는 보장은 없음."


def norm(ticker):
    t = (ticker or "").strip().upper()
    return t + ".KS" if re.fullmatch(r"\d{6}", t) else t


def is_kr(ticker):
    return ticker.endswith((".KS", ".KQ"))


def money(v, kr=False, usd_krw=None):
    """큰 금액을 읽기 쉽게. 한국 회사는 원(조·억), 미국 회사는 달러(조·억 달러) + usd_krw가 있으면 원화 환산."""
    if not isinstance(v, (int, float)):
        return None
    if kr:
        return f"{v / 1e12:,.1f}조 원" if abs(v) >= 1e12 else f"{v / 1e8:,.0f}억 원"
    # 11-21 팔란티어: 100억 달러 미만을 '19억·1억 달러'로 반올림해 숫자가 뭉개짐 → 소수 한 자리(19.1억 달러)
    s = (f"{v / 1e12:,.2f}조 달러" if abs(v) >= 1e12 else f"{v / 1e8:,.0f}억 달러" if abs(v) >= 1e10
         else f"{v / 1e8:,.1f}억 달러")
    if usd_krw:
        krw = v * usd_krw
        s += f"(약 {krw / 1e12:,.0f}조 원)" if abs(krw) >= 1e12 else f"(약 {krw / 1e8:,.0f}억 원)"
    return s


def parse_profile(info):
    """yfinance info → 회사 기본 사실(값 없는 항목은 뺌)."""
    info = info or {}
    out = {
        "name": info.get("longName") or info.get("shortName"),
        "sector": info.get("sector"), "industry": info.get("industry"),
        "country": info.get("country"), "city": info.get("city"),
        "employees": info.get("fullTimeEmployees"),
        "market_cap": info.get("marketCap"), "revenue": info.get("totalRevenue"),
        "currency": info.get("financialCurrency") or info.get("currency"),
        "summary": (info.get("longBusinessSummary") or "").strip(),
        "website": info.get("website"),
    }
    return {k: v for k, v in out.items() if v not in EMPTY}


def parse_financials(income_stmt, years=4):
    """yfinance income_stmt(행=항목, 열=회계연도 말일) → [(연도, 매출, 영업이익, 순이익)] 오래된 것부터."""
    if income_stmt is None or getattr(income_stmt, "empty", True):
        return []
    def row(*names):
        for n in names:
            if n in income_stmt.index:
                return income_stmt.loc[n]
        return None
    rev, op, net = row("Total Revenue", "Operating Revenue"), row("Operating Income"), row("Net Income", "Net Income Common Stockholders")
    if rev is None:
        return []
    out = []
    for col in income_stmt.columns:
        r = rev.get(col)
        try:
            r = float(r)
        except (TypeError, ValueError):
            continue
        if r != r:          # NaN
            continue
        f = lambda s: (float(s.get(col)) if s is not None and s.get(col) == s.get(col) and s.get(col) is not None else None)
        out.append((int(getattr(col, "year", str(col)[:4])), r, f(op), f(net)))
    out.sort(key=lambda x: x[0])
    return out[-years:]


def parse_quarters(q_stmt, n=5):
    """yfinance quarterly_income_stmt → [(분기 말일 Timestamp, 매출, 영업이익)] 오래된 것부터(12-02 T15: 기업 글이 연간 4줄뿐이라 짧음)."""
    if q_stmt is None or getattr(q_stmt, "empty", True):
        return []
    out = []
    rev = next((q_stmt.loc[k] for k in ("Total Revenue", "Operating Revenue") if k in q_stmt.index), None)
    opr = q_stmt.loc["Operating Income"] if "Operating Income" in q_stmt.index else None
    if rev is None:
        return []
    for col in q_stmt.columns:
        try:
            r = float(rev.get(col))
        except (TypeError, ValueError):
            continue
        if r != r or r <= 0:
            continue
        o = opr.get(col) if opr is not None else None
        try:
            o = float(o) if o is not None and o == o else None
        except (TypeError, ValueError):
            o = None
        out.append((col, r, o))
    out.sort(key=lambda x: x[0])
    return out[-n:]


def quarter_label(end):
    """분기 말일 → '2025년 7~9월'(회계 분기 이름은 회사마다 달라 달력 달로)."""
    m0 = (end.month - 3) % 12 + 1
    return f"{end.year}년 {m0}~{end.month}월" if m0 < end.month else f"{end.year - 1}년 {m0}월~{end.year}년 {end.month}월"


def calc_returns(close, bench=None, years=(1, 3, 5, 10)):
    """종가 → {해: (이 회사 %, 비교 지수 %)} - 달력 기준 같은 시작일, 시작일 열흘 안에 자료가 있을 때만."""
    import pandas as pd
    c = close.dropna()
    b = bench.dropna() if bench is not None else None
    out = {}
    if len(c) < 30:
        return out
    end = c.index[-1]
    for y in years:
        start = end - pd.DateOffset(years=y)
        s = c[c.index >= start]
        if s.empty or (s.index[0] - start).days > 10:
            continue
        bp = None
        if b is not None:
            bs = b[(b.index >= start) & (b.index <= end)]
            if not bs.empty and (bs.index[0] - start).days <= 10:
                bp = (bs.iloc[-1] / bs.iloc[0] - 1) * 100
        out[y] = ((s.iloc[-1] / s.iloc[0] - 1) * 100, bp)
    return out


def ratios(info, fin):
    """비율(통화와 무관): 최근 회계연도, 매출 연평균 증가, 영업이익률, PER(지난 12개월 이익), PBR."""
    info = info or {}
    out = {}
    if fin:
        y, r, op, _ = fin[-1]
        out["year"] = y
        if op is not None and r:
            out["margin"] = op / r * 100
        if len(fin) >= 2 and fin[0][1] > 0 and fin[-1][0] > fin[0][0]:
            out["growth"] = ((fin[-1][1] / fin[0][1]) ** (1 / (fin[-1][0] - fin[0][0])) - 1) * 100
            out["growth_span"] = f"{fin[0][0]}~{fin[-1][0]}"
    pe = info.get("trailingPE")
    if isinstance(pe, (int, float)) and 0 < pe < 1000:
        out["pe"] = float(pe)
    pb = info.get("priceToBook")
    fc, pc = info.get("financialCurrency"), info.get("currency")
    if fc and pc and fc != pc:      # 12-02: TSM(ADR) PBR 72.7배 - 대만 달러 장부가 ÷ 미국 달러 주가가 섞인 값
        pb = None
    if isinstance(pb, (int, float)) and 0 < pb < 200:
        out["pb"] = float(pb)
    return out


def weight_in(holdings, symbol, name=""):
    """ETF 상위 보유 종목 표(DataFrame: index=Symbol, 'Holding Percent'(0~1) / 또는 [{'symbol','name','weight'(%)}]) → 비중 %."""
    if holdings is None:
        return None
    base = symbol.split(".")[0].upper()
    if isinstance(holdings, list):
        for h in holdings:
            s = str(h.get("symbol", "")).split(".")[0].upper()
            if s == base or (name and name in str(h.get("name", ""))):
                try:
                    return float(h.get("weight"))
                except (TypeError, ValueError):
                    return None
        return None
    if getattr(holdings, "empty", True):
        return None
    for idx, r in holdings.iterrows():
        if str(idx).split(".")[0].upper() == base or (name and name.lower() in str(r.get("Name", "")).lower()):
            try:
                v = float(r.get("Holding Percent"))
            except (TypeError, ValueError):
                return None
            return v * 100 if v <= 1 else v
    return None


def div_odd_lines(div, f2):
    """해마다 배당과, 다른 해보다 확 큰 해 표시(11-21 삼성전자: 2020년이 다른 해의 2배 가까이 - 시작 해가 이런 해면
    '연평균 -11%'처럼 실제 흐름보다 나쁘게 보임). 원인(특별배당 등)은 자료에 없으니 쓰지 않게."""
    ser = div.get("series") or []
    if len(ser) < 3:
        return []
    # 11-21 엔비디아: 꾸준히 늘어난 배당(2024·2025년)을 '가운데값의 1.5배'로 이상한 해라고 표시함 →
    # 앞뒤 해(있는 쪽) 모두보다 1.5배 넘게 튄 해만(삼성전자 2020년은 다음 해의 2배라 그대로 잡힘)
    shifts = div.get("shifts") or []
    moved = {y for y, _, _ in shifts}          # 11-22: 연말 몫이 해를 넘긴 해는 '튄 해' 비교의 이웃으로 쓰지 않음(SK하이닉스 2025가 잘못 잡힘)
    odd = []
    for i, (y, v) in enumerate(ser):
        if y in moved or (y - 1) in moved:
            continue
        nb = [ser[j][1] for j in (i - 1, i + 1) if 0 <= j < len(ser) and ser[j][0] not in moved]
        if nb and min(nb) > 0 and v >= max(nb) * 1.5:
            odd.append(y)
    out = ["- 해마다 주당 배당(흐름을 읽는 데만 - 본문에 해마다 늘어놓지 말 것, 12-02 832): " + ", ".join(f"{y}년 {f2(v)}" for y, v in ser)]
    for y, prev, m in shifts:
        out.append(f"- 지급 달이 해를 넘김: {prev}년까지는 12월 지급 기록이 있었는데 {y}년에는 12월 기록이 없고 {y + 1}년 {m}월에 기록이 있음. "
                   f"그래서 {y}년 합계는 다른 해보다 적게, {y + 1}년 합계는 많게 잡혔을 수 있음 - {y}년·{y + 1}년 합계로 "
                   f"'배당을 줄였다·늘렸다·두 배'라고 쓰지 말 것. {y}년·{y + 1}년을 언급하면 '{y}년에는 12월 지급 기록이 없고 {y + 1}년 {m}월에 있음'을 바로 옆에 붙일 것(해마다 늘어놓지는 말 것)"
                   f"(왜 바뀌었는지는 자료에 없으니 짐작해 쓰지 말 것). 연평균 증가율은 {ser[0][0]}년과 {ser[-1][0]}년 두 해만 비교한 숫자")
    if odd:
        # 11-21 SK하이닉스: 마지막 해(2025년)가 튄 경우에도 '시작 해…나쁘게'라고 적어 틀린 안내 → 자리별로 다르게
        first, last = ser[0][0], ser[-1][0]
        where = "앞 해" if odd == [last] else ("다음 해" if odd == [first] else "앞뒤 해")
        if first in odd:
            effect = "시작 해가 이런 해라 연평균 증가율이 평소 흐름보다 나쁘게 나옴 - 연평균 숫자만으로 '배당이 줄고 있다'고 쓰지 말 것"
        elif last in odd:
            effect = "마지막 해가 이런 해라 연평균 증가율이 평소 흐름보다 좋게 나옴 - 연평균 숫자만으로 '배당이 꾸준히 늘었다'고 쓰지 말 것"
        else:
            effect = "중간에 튄 해가 있어 연평균 증가율만으로는 해마다 흐름이 안 보임"
        out.append(f"- {', '.join(f'{y}년' for y in odd)}은 {where}보다 지급이 크게 많았음(1.5배 넘음). "
                   f"{effect}. 연평균과 함께 이 해를 한 문장으로 짚을 것(해마다 늘어놓지는 말 것). 많았던 이유는 자료에 없으니 짐작해 쓰지 말 것")
    return out


def build(ticker, *, profile, fin, dd, div, weights, usd_krw=None, years_dd=10, quarters=None, rets=None, bench_name="", own=None, peers=None, fin_src="", q_src=""):
    """모은 자료 → (사실 자료 글, 시스템이 넣는 표 HTML). weights: [(ETF, 이름, 비중%)]."""
    from ondo.media import charts
    import guide_calcs as gc
    c = COMPANIES.get(ticker, {})
    kr = is_kr(ticker)
    code = ticker.replace(".KS", "").replace(".KQ", "")
    nm = c.get("ko") or profile.get("name") or code
    lines = [f"[회사 기본 정보 - Yahoo Finance 회사 정보]",
             f"- 이름: {nm} ({profile.get('name', c.get('en', ''))}, 종목 코드 {code}, {'한국' if kr else '미국'} 상장)"]
    from datetime import datetime, timedelta, timezone   # 12-01 지부 IMPROVE: '자료 받은 날 기준'에 날짜가 없어 작가가 '현재'로 씀
    lines.append(f"- 자료 받은 날: {(datetime.now(timezone.utc) + timedelta(hours=9)):%Y년 %-m월 %-d일}(한국 시간) - '지금·현재' 대신 이 날짜로 쓸 것")
    for label, key in (("업종(섹터)", "sector"), ("세부 업종", "industry"), ("본사 국가", "country")):
        if profile.get(key):
            lines.append(f"- {label}: {profile[key]}")
    if profile.get("employees"):
        lines.append(f"- 직원 수(정규직): {int(profile['employees']):,}명")
    if profile.get("market_cap"):
        lines.append(f"- 시가총액(자료 받은 날 기준): {money(profile['market_cap'], kr, None if kr else usd_krw)}")
    if profile.get("summary"):
        lines.append("- 회사 소개 원문(Yahoo, 영어 - 이 범위 안에서만 우리말로 풀어 쓸 것, 원문에 없는 제품·비중·순위는 쓰지 말 것): "
                     + profile["summary"][:1500])
    rows_fin = []
    if fin:
        lines.append(f"[연간 실적 - {fin_src or 'Yahoo Finance 손익계산서'}, 회계연도 기준"
                     + (". 순이익은 공시의 당기순이익(비지배지분 포함)" if "DART" in fin_src else ". 순이익은 주주 몫(지배주주)" if "SEC" in fin_src else "") + "]")
        for y, r, op, net in fin:
            parts = [f"매출 {money(r, kr)}"]
            if op is not None:
                parts.append(f"영업이익 {money(op, kr)}(영업이익률 {op / r * 100:.1f}%)")
            if net is not None:
                parts.append(f"순이익 {money(net, kr)}")
            lines.append(f"- {y}년: " + ", ".join(parts))
            rows_fin.append([f"{y}년", money(r, kr), money(op, kr) if op is not None else "-",
                             f"{op / r * 100:.1f}%" if op is not None else "-", money(net, kr) if net is not None else "-"])
        if len(fin) >= 2 and fin[0][1] > 0:
            n = fin[-1][0] - fin[0][0]
            if n > 0:
                lines.append(f"- 매출 변화: {fin[0][0]}년 → {fin[-1][0]}년 {(fin[-1][1] / fin[0][1] - 1) * 100:+.1f}% "
                             f"(연평균 {((fin[-1][1] / fin[0][1]) ** (1 / n) - 1) * 100:+.1f}%)")
    if quarters:      # 12-02 T15
        lines.append(f"[최근 분기 실적 - {q_src or 'Yahoo Finance 분기 손익계산서'}, 달력 달 기준(회사의 회계 분기 이름과 다를 수 있음)]")
        for end, r, op in quarters:
            lines.append(f"- {quarter_label(end)}: 매출 {money(r, kr)}" + (f", 영업이익 {money(op, kr)}(영업이익률 {op / r * 100:.1f}%)" if op is not None else ""))
        last = quarters[-1]
        prev = [q for q in quarters if abs((last[0] - q[0]).days - 365) <= 20]
        if len(quarters) >= 4:
            q4 = quarters[-4:]
            r4 = sum(q[1] for q in q4)
            o4 = sum(q[2] for q in q4) if all(q[2] is not None for q in q4) else None
            lines.append(f"- 최근 4개 분기 합계({q4[0][0].year - (q4[0][0].month < 3)}년 {(q4[0][0].month - 3) % 12 + 1}월~{q4[-1][0].year}년 {q4[-1][0].month}월): 매출 {money(r4, kr)}"
                         + (f", 영업이익 {money(o4, kr)}(영업이익률 {o4 / r4 * 100:.1f}%)" if o4 is not None else "")
                         + " - 연간 실적의 마지막 해와 크게 다르면 그 차이가 최근 흐름")
        if prev:
            lines.append(f"- 1년 전 같은 분기({quarter_label(prev[0][0])})보다 매출 {(last[1] / prev[0][1] - 1) * 100:+.1f}%")
    if rets:
        lines.append(f"[기간별 주가 변화 - Yahoo Finance 수정 종가(배당 포함), ondo 계산. 비교 대상: {bench_name or '시장'}(같은 시작일)]")
        for y in sorted(rets):
            a, b = rets[y]
            lines.append(f"- {y}년: {a:+.1f}%" + (f" (같은 기간 {bench_name} {b:+.1f}%)" if b is not None else ""))
    if dd:
        rec = f"{dd['recover_days']:,}일 뒤({dd['recovered']}) 고점 가격 회복" if dd["recovered"] else "아직 고점 가격을 못 되찾음"
        lines += [f"[가격 흔들림 - 최근 {years_dd}년 일별 종가(배당 제외 가격), ondo 계산]",
                  f"- 최대 낙폭: {dd['pct']:.1f}% (고점 {dd['peak']} → 바닥 {dd['trough']}, 떨어지는 데 {dd['fall_days']:,}일)",
                  f"- 회복: {rec}",
                  f"- 지금 가격의 {years_dd}년 최고가" + (f"({dd['high_date']})" if dd.get("high_date") else "") + f" 대비: {dd['now_vs_peak']:.1f}%"
                  + (" - 최고가 날짜는 최대 낙폭의 고점 날짜와 다름: '최고가'에는 이 날짜를 쓸 것" if dd.get("high_date") and dd["high_date"] != dd["peak"] else ""),
                  f"- 1,000만 원을 그 고점에 넣었다면 가장 낮을 때 평가액: {gc._won(10_000_000 * (1 + dd['pct'] / 100))}"]
    if div:
        f2 = (lambda v: f"{v:,.0f}원") if kr else (lambda v: f"${v:.3f}" if abs(v) < 0.1 else f"${v:.2f}")   # 11-21 아주 작은 배당($0.016)이 $0.02로 뭉개짐
        lines += ["[배당 - Yahoo Finance 배당 지급 기록, 다 찬 해만, 세전]",
                  f"- 주당 연간 배당: {div['y0']}년 {f2(div['div0'])} → {div['y1']}년 {f2(div['div1'])}, {div['years']}년 연평균 {div['cagr']:+.1f}%",
                  f"- 지금 가격 기준 배당률: {div['yield_now']:.2f}%"]
        lines += div_odd_lines(div, f2)
    elif div is None:
        lines.append("[배당] - 배당 기록이 짧거나 없어 계산하지 않음(배당 이야기는 쓰지 말 것)")
    rows_w = []
    if weights:
        lines.append(f"[이 회사를 담은 ETF - 각 ETF 상위 보유 종목 자료(Yahoo Finance{'·네이버 금융' if kr else ''}). 제공처가 갱신한 날은 확인 안 됨(12-02 854: Yahoo 비중이 열흘 넘게 그대로) - '○월 ○일 기준'이라고 날짜를 붙이지 말 것]")
        for etf, ename, w in weights:
            share = 1_000_000 * w / 100
            lines.append(f"- {etf.replace('.KS', '')}({ename}): {nm} 비중 {w:.2f}% → 이 ETF에 100만 원을 넣으면 그중 약 {gc._won(share)}이 {nm} 몫")
            rows_w.append([f"{etf.replace('.KS', '')}" + (f" {ename}" if ename and ename != etf else ""), f"{w:.2f}%", gc._won(share)])
        lines.append("- 비중은 매일 조금씩 바뀜(가격 변동·리밸런싱). 직접 사면 산 돈 전부가 이 회사(내 자산 전부가 아님), ETF로 사면 나머지는 다른 종목에 나뉨 - 어느 쪽이 낫다고 판단하지 말 것")
    rows_p = []
    if own and (own.get("pe") or own.get("margin") is not None):
        lines.append("[같은 업종 회사와 비율로 보기 - " + ("PER은 Yahoo Finance, 매출 증가·영업이익률은 공시 대조 값" if fin_src else "Yahoo Finance") + ", 자료 받은 날 기준. PER은 지난 12개월 이익 기준(앞으로의 예상 아님). "
                     "비율만 비교하고 어느 회사가 낫다·싸다·비싸다고 판단하지 말 것. "
                     "이 섹션에서는 이 회사의 연간 매출·성장률·영업이익률 숫자를 다시 쓰지 말고(앞 섹션에서 이미 씀 - 12-08 881 2번), "
                     "다른 회사와의 차이(%p·배)로만 말할 것]")
        def _pline(nm_, r):
            parts = []
            if r.get("growth") is not None:
                parts.append(f"매출 연평균 {r['growth']:+.1f}%({r['growth_span']})")
            if r.get("margin") is not None:
                parts.append(f"영업이익률 {r['margin']:.1f}%({r['year']}년)")
            if r.get("pe"):
                parts.append(f"PER {r['pe']:.1f}배")
            if r.get("pb"):
                parts.append(f"PBR {r['pb']:.1f}배")
            return parts
        _yrs_all = {r.get("year") for _n, r in [(nm, own)] + [(pk, pr) for _pt, pk, pr in (peers or [])] if r.get("year")}
        for nm_, r in [(nm, own)] + [(pk, pr) for _pt, pk, pr in (peers or [])]:
            parts = _pline(nm_, r)
            if parts:
                lines.append(f"- {nm_}: " + ", ".join(parts))
                rows_p.append([nm_, f"{r['growth']:+.1f}%" if r.get("growth") is not None else "-",
                               (f"{r['margin']:.1f}% ({r['year']})" if len(_yrs_all) >= 2 else f"{r['margin']:.1f}%") if r.get("margin") is not None else "-",
                               f"{r['pe']:.1f}배" if r.get("pe") else "-"])
        _yrs = {r.get("year") for _n, r in [(nm, own)] + [(pk, pr) for _pt, pk, pr in (peers or [])] if r.get("year")}
        if len(_yrs) >= 2:   # 12-02 854: 도요타 2023~2026 vs 테슬라 2022~2025
            lines.append(f"- 주의: 회사마다 회계연도가 달라 기간이 다름({', '.join(str(y) for y in sorted(_yrs))}년) - 기간이 다른 숫자를 한 문장에 나란히 놓고 비교하지 말고, 쓸 때는 각 숫자 옆에 기간을 붙일 것")
        _pes = [(pk, pr["pe"]) for _pt, pk, pr in (peers or []) if pr.get("pe")]
        if own.get("pe") and _pes:   # 12-03 832 1·3차: 업종 비교를 회사마다 줄글로 늘어놓음(C8 2번) → 쓸 문장 하나를 코드가 짚어 줌
            lines.append(f"[업종 비교를 읽을 점 - 코드 계산, 문장 하나로만(회사마다 숫자를 늘어놓지 말 것 - 표가 보여 줌)] "
                         f"PER은 모든 회사가 같은 기준(지난 12개월 이익)이라 나란히 둘 수 있음: {nm} {own['pe']:.1f}배 = 주가가 1주당 지난 12개월 이익의 {own['pe']:.1f}배"
                         f"(같은 업종 " + ", ".join(f"{k} {v:.1f}배" for k, v in _pes) + "). "
                         + ("매출 증가·이익률은 회계연도가 달라 나란히 두지 말고 이 회사 숫자만 그 기간과 함께." if len(_yrs) >= 2 else ""))
        if len(rows_p) < 2:
            rows_p = []
    facts = "\n".join(lines) + "\n"
    html = ""
    if rows_fin:
        html += charts.table_html(f"{nm} 연간 실적", ["회계연도", "매출", "영업이익", "영업이익률", "순이익"], rows_fin,
                                  f"{fin_src or 'Yahoo Finance 손익계산서'}(회계연도 기준), ondo 정리." + ("" if kr else " 달러 기준."))
    if rows_p:
        html += charts.table_html(f"{nm} · 같은 업종 회사 비율 비교", ["회사", "매출 연평균 증가", "영업이익률", "PER"], rows_p,
                                  ("PER: Yahoo Finance(자료 받은 날 기준), 매출 증가·영업이익률: 공시(SEC·DART) 대조 값" if fin_src else "Yahoo Finance(자료 받은 날 기준)") + ", ondo 계산. 매출 증가는 최근 회계연도까지의 연평균, PER은 지난 12개월 이익 기준. 회사마다 회계연도가 다를 수 있음.")
    if rows_w:
        html += charts.table_html(f"ETF로 사면 {eun(nm)} 얼마나 들어갈까", ["ETF", f"{nm} 비중", "100만 원 중 몫"], rows_w,
                                  "각 ETF 상위 보유 종목 자료(제공처 갱신 시점 기준), ondo 계산. 비중은 매일 바뀜. " + PAST_NOTE.replace("과거 자료로 계산한 값일 뿐 ", ""))
    return facts, html


RULES = (
    "- [기업 소개 글 범위] 이 글은 회사가 무엇을 하는지·규모·숫자(실적·낙폭·배당·ETF 비중)를 정리하는 글입니다. "
    "신제품·발표·최근 뉴스·소송·경영진 이야기는 쓰지 마세요(자료에 없음 - 제품·기술 소식은 다른 글에서 따로 다룹니다).\n"
    "- [전망 금지] 목표주가·앞으로의 실적 전망·증권사 의견·'성장이 기대된다' 같은 예측을 쓰지 마세요. 과거와 지금의 숫자만.\n"
    "- [사업 설명] 회사 소개는 자료의 Yahoo 소개 원문 범위 안에서만 쓰세요. 원문에 없는 제품별 매출 비중·시장 점유율·순위는 쓰지 마세요.\n"
    "- [직접 vs ETF] 직접 사는 것과 ETF로 사는 것 중 무엇이 낫다고 판단하지 마세요. 비중 숫자로 '얼마가 들어가는지'만 보여 주세요.\n"
    "- [ETF 몫 나열 금지] 시스템 표에 ETF별 '100만 원 중 몫'이 이미 있습니다. 본문에서 ETF마다 'A에 100만 원을 넣으면 약 N만 원…'을 다시 늘어놓지 말고, "
    "가장 큰 비중 하나와 그 숫자가 독자에게 뜻하는 것(그 회사 주가가 떨어질 때 내 돈 가운데 얼마가 그 하락을 겪는지)만 쓰세요(12-01 854·832·881·887 같은 꼴).\n"
    "- [비율 비교] 같은 업종 비교 자료가 있으면 숫자를 회사마다 늘어놓지 말고, 이 회사가 어디서 갈리는지(성장·이익률·PER 중 가장 크게 다른 것 하나)와 그 비율이 뜻하는 것(PER 30배 = 지금 주가가 1주당 지난 12개월 이익의 30배)만 쓰세요. 싸다·비싸다·낫다는 판단 금지.\n"
    "- [분기·기간 수익률] 최근 분기는 연간 흐름과 같은 방향인지 다른지 한 가지로, 기간별 주가 변화는 시장(비교 ETF)보다 앞섰는지 뒤졌는지와 그 차이가 가장 큰 기간 하나로 쓰세요.\n"
)


# ------------------------------------------------------------
# 자료 받기(네트워크) + 진입점
# ------------------------------------------------------------

def verify_fin(ticker, fin):
    """12-08: 연간 실적을 공시 원문과 대조해 공시 값으로 - 한국은 DART, 미국은 SEC. 반환 (fin, 출처 설명, 어긋남)."""
    from ondo import dart, sec
    return dart.check(ticker, fin) if is_kr(ticker) else sec.check(ticker, fin)


def _collect(ticker, ea, macro_data):
    import yfinance as yf
    import guide_calcs as gc
    t = yf.Ticker(ticker)
    try:
        profile = parse_profile(t.info)
    except Exception as e:
        print(f"⚠️ 회사 정보 실패: {type(e).__name__}: {e}")
        profile = {}
    try:
        fin = parse_financials(t.income_stmt)
    except Exception as e:
        print(f"⚠️ 실적 자료 실패: {type(e).__name__}: {e}")
        fin = []
    fin, fin_src, _ = verify_fin(ticker, fin)
    h = gc._hist(ticker, period="10y")
    hp = gc._hist(ticker, period="10y", adjust=False)    # 12-08: 낙폭·최고가는 원래 주가로(자료 줄 '배당 제외 가격'과 맞춤, 뉴스의 '사상 최고가'와 같은 기준)
    dd = gc.calc_drawdown(hp["Close"]) if hp is not None else None
    extra = {"quarters": [], "rets": {}, "bench_name": "", "own": {}, "peers": [], "fin_src": fin_src, "q_src": ""}     # 12-02 T15
    try:
        from ondo import sec            # 12-08: 미국 회사 분기도 SEC 공시 값으로(테슬라: Yahoo가 구조조정 비용을 빼 영업이익이 큼)
        from ondo import dart
        _q = parse_quarters(t.quarterly_income_stmt)
        extra["quarters"], extra["q_src"] = dart.check_quarters(ticker, _q) if is_kr(ticker) else sec.check_quarters(ticker, _q)
    except Exception as e:
        print(f"⚠️ 분기 실적 실패: {type(e).__name__}: {e}")
    try:
        bt, bn = ("069500.KS", "KODEX 200(코스피 200 ETF)") if is_kr(ticker) else ("SPY", "S&P 500 ETF(SPY)")
        bh = gc._hist(bt, period="10y")
        if h is not None:
            extra["rets"] = calc_returns(h["Close"], bh["Close"] if bh is not None else None)
            extra["bench_name"] = bn
    except Exception as e:
        print(f"⚠️ 기간 수익률 실패: {type(e).__name__}: {e}")
    try:
        extra["own"] = ratios(t.info, fin)
    except Exception as e:
        print(f"⚠️ 비율 실패: {type(e).__name__}: {e}")
    for pt, pk in COMPANIES.get(ticker, {}).get("peers", []):
        try:
            pt_ = yf.Ticker(pt)
            r = ratios(pt_.info, verify_fin(pt, parse_financials(pt_.income_stmt))[0])
            if r:
                extra["peers"].append((pt, pk, r))
        except Exception as e:
            print(f"⚠️ 비교 회사 {pt} 실패: {type(e).__name__}: {e}")
    div = None
    try:
        hd = gc._hist(ticker, period="10y", adjust=False)
        if hd is not None and "Dividends" in hd:
            div = gc.calc_dividend(hd["Dividends"][hd["Dividends"] > 0], hd["Close"], years=5)
            if div is None and float(hd["Dividends"].sum()) > 0:
                div = False          # 배당은 있으나 5년치가 안 됨 → '배당 쓰지 말 것' 줄도 안 넣음
    except Exception as e:
        print(f"⚠️ 배당 자료 실패: {type(e).__name__}: {e}")
    c = COMPANIES.get(ticker, {})
    weights, driver = [], None
    try:
        for etf in c.get("etfs", []):
            w, ename = None, etf
            try:
                if is_kr(etf):
                    if driver is None:
                        driver = ea._create_chrome_driver()
                    d = ea.get_etf_real_data(etf, driver, macro_data) or {}
                    ename = d.get("name") or etf
                    w = weight_in(d.get("top_holdings") or [], ticker, c.get("ko", ""))
                else:
                    fd = yf.Ticker(etf).funds_data
                    w = weight_in(fd.top_holdings, ticker, c.get("en", ""))
                    try:
                        inf = yf.Ticker(etf).info      # 11-20: shortName은 잘림('…S&P 500 ETF T') → longName 먼저
                        ename = inf.get("longName") or inf.get("shortName") or etf
                    except Exception:
                        ename = etf
            except Exception as e:
                print(f"⚠️ {etf} 보유 종목 실패: {type(e).__name__}: {e}")
            if isinstance(w, (int, float)) and 0 < w <= 100:
                weights.append((etf, ename, w))
    finally:
        if driver:
            driver.quit()
    return profile, fin, dd, div, weights, extra


def title_seed(ticker, has_weights=True, has_div=True):
    c = COMPANIES.get(ticker, {})
    nm = c.get("ko") or ticker
    tail = ", 그리고 ETF로 사면 담기는 비중" if has_weights else ""      # 11-21: 비중 자료 없으면 제목에서도 뺌
    head = "매출·낙폭·배당" if has_div else "매출·낙폭"                 # 11-22 테슬라: 배당 없는데 제목에 '배당' → 첫 판 '치명'
    return f"{eun(nm)} 어떤 회사인가: {head}{tail}"


def company_lead(ticker, fin=None, dd=None, rets=None, bench_name="", own=None, quarters=None):
    """12-02 832: 제목·첫 섹션을 '네 가지 나열' 대신 자료에서 가장 눈에 띄는 대비 하나로(나라 글 lead와 같은 꼴).
    숫자는 자료 문구와 같은 꼴(+100.0%)로 - 제목 숫자가 자료에 있어야 함. 반환 (제목 씨앗, lead) 또는 (None, None)."""
    nm = COMPANIES.get(ticker, {}).get("ko") or ticker
    own, rets, fin = own or {}, rets or {}, fin or []
    g, span = own.get("growth"), own.get("growth_span", "")
    r1 = rets.get(1)
    m0 = fin[0][2] / fin[0][1] * 100 if fin and fin[0][1] and fin[0][2] is not None else None
    m1 = own.get("margin")
    rv = (f"연간 매출 {fin[0][0]}년→{fin[-1][0]}년 {(fin[-1][1] / fin[0][1] - 1) * 100:+.1f}%"
          if len(fin) >= 2 and fin[0][1] and fin[-1][1] else "")
    if g is not None and g >= 15 and r1 and r1[1] is not None and r1[0] < r1[1]:
        return (f"{nm}, 매출이 연평균 {g:+.1f}% 늘 때 주가는 얼마나 따라왔나",
                {"q": f"{nm}의 매출은 연평균 {g:+.1f}%({span}) 늘었는데, 주가는 최근 1년 {r1[0]:+.1f}%로 같은 기간 {bench_name or '시장'} {r1[1]:+.1f}%보다 낮았다 - 실적과 주가는 어떻게 따로 움직였나",
                 "words": ["매출", "주가"], "read": _y1_read(dd, r1, quarters),
                 "answer": f"매출 연평균 {g:+.1f}%({span}) vs 주가 최근 1년 {r1[0]:+.1f}%({bench_name or '시장'} {r1[1]:+.1f}%)"})
    if m0 is not None and m1 is not None and m0 - m1 >= 5:
        return (f"{nm}, 영업이익률이 {m0:.1f}%에서 {m1:.1f}%로 줄어드는 동안 주가는 어떻게 움직였나",
                {"q": f"{nm}의 영업이익률은 {fin[0][0]}년 {m0:.1f}%에서 {fin[-1][0]}년 {m1:.1f}%로 줄었다 - 그동안 매출과 주가는 어떻게 움직였나",
                 "words": ["영업이익률", "이익률"],
                 "answer": f"영업이익률 {fin[0][0]}년 {m0:.1f}% → {fin[-1][0]}년 {m1:.1f}%" + (f", 같은 기간 {rv}" if rv else "")})
    if dd and dd.get("now_vs_peak") is not None and dd["now_vs_peak"] <= -25:
        hd = f"({dd['high_date']})" if dd.get("high_date") else ""
        return (f"{nm} 주가는 최고가에서 얼마나 내려와 있고, 그동안 실적은 어떻게 변했나",
                {"q": f"{nm} 주가는 10년 최고가{hd}보다 {dd['now_vs_peak']:.1f}% 낮다 - 그동안 매출·이익은 어떻게 변했나",
                 "words": ["최고가"],
                 "answer": f"주가는 10년 최고가{hd}보다 {dd['now_vs_peak']:.1f}% 낮음" + (f", 그동안 {rv}" if rv else "")})
    if g is not None and m1 is not None:
        return (f"{nm}, 매출 연평균 {g:+.1f}%·영업이익률 {m1:.1f}%는 같은 업종과 비교하면 어떤가",
                {"q": f"{nm}의 매출 연평균 {g:+.1f}%({span})·영업이익률 {m1:.1f}%는 같은 업종 회사와 비교하면 어느 정도인가(비율만, 낫다·싸다 판단 없이)",
                 "words": ["같은 업종", "업종"]})
    return None, None


def judge_line(fin, quarters):
    """독자가 다음에 볼 기준 한 줄: 최근 분기 영업이익률과 최근 연간 영업이익률의 차이(도입·표 숫자 되풀이를 피해 차이만)."""
    if not fin or not quarters or fin[-1][2] is None or not fin[-1][1]:
        return ""
    end, r, op = quarters[-1]
    if not r or op is None:
        return ""
    d = op / r * 100 - fin[-1][2] / fin[-1][1] * 100
    if abs(d) < 0.5:
        word, look = "과 거의 같음(차이 0.5%p 안)", "연간 수준에서 벗어나는가"
    else:
        word, look = f"보다 {abs(d):.1f}%p {'높음' if d > 0 else '낮음'}", "이 차이가 이어지는가(숫자는 이 차이만)"
    return (f"[판단 기준 - 본문 섹션 하나에 한 번, 정리에는 쓰지 말 것, 도입·표 숫자는 다시 쓰지 말 것] 최근 분기({quarter_label(end)}) 영업이익률은 "
            f"{fin[-1][0]}년 연간{word} → 새 분기 실적이 나오면 볼 것: {look}")


def _y1_read(dd, r1, quarters):
    """12-02 832 2차(같은 원인 2번째): '매출↑·1년 주가↓'에 답할 경로 한 줄 - 작가가 조각(최고가 날짜·낙폭)을 못 이어
    '시장 여건' 같은 원인을 지어냄. 최고가 뒤 기간의 분기 실적이 자료에 없으면 그 점도 적음."""
    out = []
    if dd and dd.get("y1_to_high") is not None and dd.get("now_vs_peak") is not None:
        out.append(f"1년 전({dd['y1_start']}) 가격에서 10년 최고가({dd['high_date']})까지 {dd['y1_to_high']:+.1f}% 올랐다가 "
                   f"지금은 그 최고가보다 {dd['now_vs_peak']:.1f}% 낮음 - 1년 {r1[0]:+.1f}%는 최고가 뒤 하락이 만든 숫자")
        if quarters:
            last = quarters[-1][0]
            if f"{last:%Y-%m-%d}" < dd["high_date"]:
                out.append(f"주가가 내린 기간({dd['high_date']} 뒤)의 분기 실적은 이 자료에 아직 없음(분기 자료 끝 {quarter_label(last)}) "
                           "- 이 하락을 실적·시장 여건 때문이라고 쓰지 말고, 자료에 없다고 쓸 것")
    return out


def closing_html(ticker, weights, has_div=True, fin_src=""):
    from ondo.media import sources
    links = [sources.ticker_link(ticker)] + [sources.ticker_link(e) for e, _, _ in weights]
    kr = is_kr(ticker)
    return ('<div style="margin-top:30px;padding:16px;background:#f8f9fa;border-radius:6px;font-size:13px;line-height:1.7;">'
            '<strong>📌 데이터 출처</strong><br/>회사 정보·실적·가격' + ("·배당" if has_div else "") + ("·ETF 보유 종목" if weights and not kr else "")
            + ": Yahoo Finance" + (f", 연간 실적: {fin_src}" if fin_src else "") + (", 국내 ETF 보유 종목: 네이버 금융" if kr and weights else "")   # 11-21: 비중 못 받았으면 안 적음
            + sources.check_line(links) + "</div>"
            '<p style="margin-top:20px;font-size:12px;color:#5c6575;line-height:1.7;">'
            "이 글은 공개 데이터를 정리한 정보 제공용 글이며, 특정 종목의 매수·매도를 권유하지 않습니다. 투자 판단과 책임은 본인에게 있습니다.</p>")


def run_company(ticker, ea):
    ticker = norm(ticker)
    if ticker not in COMPANIES:
        print(f"❌ 아직 준비 안 된 회사: {ticker} (ondo/company.py COMPANIES에 넣어야 함)")
        return
    macro = ea.get_macro_data()
    try:
        usd_krw = float(str(macro.get("usd_krw", "")).replace("원", "").replace(",", ""))
    except ValueError:
        usd_krw = None
    profile, fin, dd, div, weights, extra = _collect(ticker, ea, macro)
    if not profile and not fin and not dd:
        print("❌ 자료를 거의 못 받아 글을 쓰지 않음")
        return
    facts, visual = build(ticker, profile=profile, fin=fin, dd=dd, div=div, weights=weights, usd_krw=usd_krw, **extra)
    from topic_engine import produce_article
    import explainer_engine as xe
    c = COMPANIES[ticker]
    # 11-21 알파벳: 배당이 5년치가 안 되면(div=False) 제목·출처에 '배당'을 넣지 않음 - bool(div)
    t_lead, lead = company_lead(ticker, fin=fin, dd=dd, rets=extra.get("rets"), bench_name=extra.get("bench_name", ""), own=extra.get("own"),
                                 quarters=extra.get("quarters"))
    if lead and lead.get("answer"):     # 12-08 881: 도입 첫 문단에 제목 질문의 답이 없다는 지적 2번 - 나라·비교 글처럼 코드가 답 한 쌍을 줌
        facts = (f"[이 글의 답 - 도입 첫 문단에 한 번, 이 숫자 그대로] {lead['answer']} - 첫 섹션은 이 숫자를 다시 늘어놓지 말고 "
                 "그렇게 된 과정(어느 해·어느 분기에 꺾였나)을 풀이\n") + facts
        lead["intro_answered"] = True
        lead["intro_note"] = "그렇게 된 과정(어느 해·어느 분기에 꺾이거나 늘었나)"
        # 12-09 881 4차: 첫 섹션 질문이 숫자 질문('실적은 어떻게 변했나')이면 기획이 제목을 그 꼴로 잡고 작가가 도입 숫자를
        # 연간 줄글로 되풀이(1~4차 매번) → 도입이 답했으면 첫 섹션 질문을 '과정' 질문으로 바꿈. 원인은 자료에 없으니 단정 금지
        lead["q"] = (f"{c['ko']}의 이 숫자는 어느 해·어느 분기에 만들어졌나 - 전환점 하나(영업이익률이 꺾이거나 늘어난 해·분기)만 짚고, "
                     "연간 숫자는 표에 맡기며, 주가가 움직인 이유는 자료에 없으니 단정하지 말 것")
        lead["words"] = ["전환점", "분기", "꺾", "어느 해"]     # 첫 섹션 소제목·목표가 과정 질문을 받았나(_lead_missed)
    jl = judge_line(fin, extra.get("quarters"))
    if jl:                              # 12-08 881: '판단 기준' 누락 2번(1·2차) - 비교 글처럼 코드가 차이 하나를 줌
        facts += "\n" + jl + "\n"
    if lead and lead.get("read"):       # 12-02 832 2차: 첫 섹션 질문에 답할 경로(코드 계산)
        facts += "\n[첫 섹션 질문을 읽을 점 - 코드 계산, 이 순서로 이어 쓸 것]\n" + "\n".join(f"- {x}" for x in lead["read"]) + "\n"
    produce_article(kind_label="기업 소개", title_seed=t_lead or title_seed(ticker, bool(weights), bool(div)), facts_text=facts, lead=lead,
                    rules=xe._SECTION_RULES + RULES + ("- [표 금지] 이 글에는 시스템이 계산표를 넣습니다. 본문에 <table>을 새로 만들지 말고, "
                                                       "표의 숫자를 문장에서 다시 늘어놓지 말고, 전환점 하나와 그 숫자가 뜻하는 것만 쓰세요(12-01 854·870).\n" if "<table" in visual else ""),
                    category_label="ETF/기업 소개", article_type="company", topic_id=ticker.replace(".KS", ""),
                    closing_html=closing_html(ticker, weights, bool(div), extra.get("fin_src", "")), visual_html=visual,
                    meta={"company": ticker, "company_ko": c["ko"], "tags": [c["ko"], country_tag(ticker)]}, search_seed=c.get("seed", ""))
