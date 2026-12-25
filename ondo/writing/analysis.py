"""ETF 종목 분석 글을 새 편집국으로 쓴다(4단계, 2026-10-31).

예전 5조각 방식(etf_auto._generate_chained_article)은 끄고(되돌리려면 .env에 ANALYSIS_WRITER=legacy),
etf_auto가 이미 계산해 둔 자료(collected_context)와 코드가 만든 그래프·표를 그대로 받아:
  1) 그래프·표를 "시각 자료 서랍"에 넣고 → 기획이 글마다 2~3개를 골라 섹션 뒤에 배치
  2) 글은 편집국(한 번에 쓰기 + 검토 3명 + 고쳐쓰기)이 씀
  3) 맨 위에 온도 서명 띠(숫자만)
서랍에 넣지 않는 것: 연령별 포트폴리오, 경제 사이클, 매매 타이밍, 가상 포트폴리오, 반박 섹션, 투자 매력도 점수
(다른 ETF에도 그대로 들어가는 일반론이거나, 점수·타이밍이 투자 권유처럼 읽혀서),
계좌별 실수료 비교표(etf_auto._add_fee_comparison_table - 1억 원을 ISA·연금저축에 한 번에 넣는다고 가정(연 납입 한도 초과),
국내 대체 ETF 보수를 같은 값으로 가정, 10년 이익에 한 번에 과세 → 오해 소지. 대신 "tax" 계좌별 세금 계산표).
"""
import html as _html
import re

# (id, 이름, 무엇을 보여주는지, 어울리는 글) - 순서가 기본 우선순위(기획이 못 고르면 앞의 2개)
DRAWER_SPEC = [
    ("basic", "기본 정보 카드", "보수·배당·기간별 수익률·최대 낙폭 같은 핵심 숫자 카드", "모든 분석 글"),
    ("backtest", "거치식 vs 적립식 그래프", "같은 돈을 한 번에 넣었을 때와 매달 나눠 넣었을 때의 평가금액 변화(움직이는 그래프)",
     "장기 투자, 투자 방법"),
    ("competition", "비슷한 ETF 비교표", "같은 지수·비슷한 ETF와 보수·규모·수익률 비교", "비교, 상품 선택"),
    ("risk", "위기 시나리오 표", "과거 하락장 기준으로 계좌가 얼마나 줄 수 있는지", "위험, 하락장"),
    ("tax", "계좌별 세금 계산표", "한 해 이익 200만~2,000만 원일 때 해외 직접투자·국내 상장(일반계좌·ISA·연금저축)의 예상 세금(표+그래프)",
     "세금, 계좌, 한국 투자자 비용"),
    ("calendar", "손익 캘린더", "최근 몇 달 동안 날짜별로 오르고 내린 정도", "최근 흐름, 변동성"),
    ("sector", "섹터 구성", "어떤 산업에 얼마나 투자하는지", "구성, 경기 민감도"),
    ("scenario", "투자 시나리오 표", "상승·횡보·하락 시나리오별 결과", "전망, 시나리오"),
    ("macro", "시장 환경 온도계 전체", "변동성·밸류에이션·환율·인플레이션 4개 게이지", "시장 상황 자체가 주제일 때"),
]

ANALYSIS_RULES = (
    "- [계좌 원칙] 해외(미국 등) 상장 ETF는 ISA·연금저축·IRP로 직접 살 수 없습니다. 이 계좌를 언급할 때는 "
    "글 전체에서 한 문장으로, 같은 지수의 국내 상장 ETF로만 설명하세요(본문·FAQ에 되풀이 금지 - 11-24). 문장은 '국내 상장 ETF로 받을 수 있다'처럼 사실로 쓰고, "
    "'선택해야/매수해야/활용해야 합니다'처럼 행동을 요구하는 꼴은 쓰지 마세요(정책 담당이 권유로 봄).\n"
    "- [투자 권유 금지] '지금 사세요', '매수 적기', '확실한 수익' 같은 표현은 금지. 판단 기준을 알려주는 글로 쓰세요.\n"
    "- [분석 원칙] 이 ETF만의 숫자(보수, 배당 내역, 기간별 수익률, 낙폭, 구성)로 설명하세요. "
    "연령별 포트폴리오·경제 사이클 같은 어느 ETF에나 들어갈 일반론 섹션은 만들지 마세요.\n"
    "- [배당 원칙] 배당 내역·증감률은 자료의 값을 그대로 쓰고, 표와 본문이 다른 숫자를 쓰지 않게 하세요. "
    "날짜별 배당은 나열하지 말고 가장 최근 값과 '같은 시기 비교'로 설명하세요. 배당이 늘거나 준 이유는 자료에 없으면 짐작하지 마세요.\n"
    # 11-11(6-10): 자료 이름표에 있던 안내를 작가 전용 규칙으로 옮김(검토는 이 규칙을 보지 않음)
    "- [비교 원칙] 두 ETF 비교에서 자료에 없는 기준(추적오차·호가 차이·기타 비용 등)은 만들지 마세요.\n"
)


def demote_headings(block):
    """서랍 자료 안의 제목 태그를 굵은 글씨로 바꾼다(글의 목차·구조는 작가의 섹션만 갖도록)."""
    return re.sub(r"<h[1-4]([^>]*)>(.*?)</h[1-4]>",
                  r'<p class="ondo-figtitle" style="font-weight:700;margin:6px 0 8px;">\2</p>', block or "", flags=re.S)


def build_drawer(blocks):
    """blocks: {id: html}. 내용이 있는 것만 서랍에 넣는다. 반환: (drawer 목록, {id: html})."""
    drawer, html_by_id = [], {}
    for sid, name, desc, fits in DRAWER_SPEC:
        h = (blocks or {}).get(sid) or ""
        if len(re.sub(r"<[^>]+>", "", h).strip()) < 10 and "<script" not in h:
            continue
        plain = re.sub(r"\s+", " ", re.sub(r"<(script|style)[^>]*>.*?</\1>|<[^>]+>", " ", h, flags=re.S)).strip()
        drawer.append({"id": sid, "name": name, "desc": desc, "fits": fits, "text": plain[:3000]})
        html_by_id[sid] = f'<div class="ondo-visual" data-visual="{sid}" style="margin:26px 0;">{demote_headings(h)}</div>'
    return drawer, html_by_id


def strip_advice(facts_text):
    """예전 '투자 온도계' 해석 문장(매수 시점 판단)은 자료에서 뺀다."""
    return re.sub(r"\[투자 온도계\][^\[]*", "", facts_text or "")


def recent_visual_combos(state, n=3):
    out = []
    for a in reversed((state or {}).get("articles", [])):
        meta = (a.get("topic_data") or {}).get("_meta") or {}
        if meta.get("article_type") in ("analysis", "comparison") and meta.get("visuals"):
            out.append(meta["visuals"])
        if len(out) >= n:
            break
    return out


def closing_html(news, tickers=None):
    from ondo.media import sources
    esc = _html.escape
    check = sources.check_line([sources.ticker_link(t) for t in (tickers or [])])
    items = "".join(f'<li><a href="{esc(n["url"])}" target="_blank" rel="noopener">{esc(n["source"])}</a> - {esc(n["title"])}</li>'
                    for n in news or [] if n.get("url"))
    return ('<div style="margin-top:30px;padding:16px;background:#f8f9fa;border-radius:6px;font-size:13px;line-height:1.7;">'
            "<strong>📌 데이터 출처</strong><br/>ETF 가격·배당: Yahoo Finance, 국내 ETF 정보: 네이버 금융·KRX, "
            "그래프·표: ondo가 위 자료로 직접 계산" + check
            + (f'<ul style="margin:8px 0 0 18px;">{items}</ul>' if items else "") + "</div>"
            '<p style="margin-top:20px;font-size:12px;color:#5c6575;line-height:1.7;">이 글은 공개 데이터를 정리한 정보 제공용 글이며, '
            "특정 상품의 매수·매도를 권유하지 않습니다. 투자 판단과 책임은 본인에게 있습니다.</p>")


def insert_visuals(body, picks, html_by_id):
    """'섹션 k 뒤' = k+1번째 <h3>(다음 섹션·FAQ·정리) 바로 앞. 그 앞의 구분선(div)보다도 앞에 넣는다."""
    heads = [m.start() for m in re.finditer(r"<h3[\s>]", body)]
    divider = '<div style="width:100%; height:1px; background-color:#ddd; margin:40px 0;"></div>'
    inserts = []
    for p in picks or []:
        h = html_by_id.get(p["id"])
        if not h:
            continue
        k = p["after_section"]
        if k < len(heads):
            pos = heads[k]
            if body[:pos].rstrip().endswith(divider):
                pos = body[:pos].rstrip().rfind(divider)
        else:
            pos = len(body)
        inserts.append((pos, h))
    for pos, h in sorted(inserts, key=lambda x: x[0], reverse=True):
        body = body[:pos] + h + body[pos:]
    return body


# ------------------------------------------------------------
# 자료표: etf_auto가 모은 원래 값으로 새로 만든다(2026-10-31).
# 예전 자료 덩어리(collected_context)에는 옛 AI용 지시문, 투자 매력도 점수, 오해하기 쉬운 이름표
# ("배당 1억 기준 160,500원" - 실제로는 투자금 1억 원의 배당에 붙는 세금)가 섞여 있어 작가가 잘못 읽었다.
# 원칙: 항목마다 기간·단위·기준을 이름표에 붙이고, 값이 없으면 줄 자체를 뺀다.
# ------------------------------------------------------------
_EMPTY = ("", None, "정보 없음", "N/A", "-", "기록 없음", "공식 홈페이지 정보 없음")


def _pct(v):
    return f"{v:+.2f}%" if isinstance(v, (int, float)) and v == v else None   # 12-17: nan은 '+nan%'로 나갔음(IVV)


def _num(s):
    try:
        return float(str(s).replace("%", "").replace(",", "").strip())
    except (TypeError, ValueError):
        return None


def _won(v):
    return f"약 {round(v / 10000):,}만 원" if v >= 10000 else f"약 {round(v):,}원"


def _line(label, value):
    return f"- {label}: {value}" if value not in _EMPTY else None


def _mdd_story(m):
    """'고점 → 바닥 → 회복'을 한 줄로. 회복 못 했으면 지금 고점 대비 위치를 말한다."""
    if not m or not m.get("peak"):
        return None
    t = f"{m['peak']} 고점에서 {m['trough']} 바닥까지 {m['pct']:+.2f}%"
    if m.get("fall_days") is not None:
        t += f"(약 {m['fall_days']}일 동안 하락)"
    if m.get("recovered"):
        t += f", 그 뒤 {m['recovered']}에 고점 가격을 되찾음(바닥에서 약 {m['recover_days']}일 걸림)"
    else:
        t += f", 아직 그 고점 가격을 되찾지 못함(지금 고점 대비 {m['now_vs_peak']:+.2f}%)"
    return t + ". 배당(분배금) 재투자 기준(수정주가)"


_KR_NON_EQUITY_WORDS = ("채", "금리", "CD", "KOFR", "머니마켓", "MMF", "단기자금", "통안", "레버리지", "인버스", "선물", "커버드콜")


def kr_equity_tax_free(d):
    """국내 주식형이라 매매차익 비과세로 볼 수 있나(자료가 국내 자산 + 채권·파생 낱말 없음). 모르면 False(12-02 1136)."""
    d = d or {}
    if not str(d.get("fx_exposure", "")).startswith("없음 (국내 상장, 국내 자산"):
        return False
    n = f"{d.get('name') or ''} {d.get('index') or ''}"
    return not any(w.lower() in n.lower() for w in _KR_NON_EQUITY_WORDS)


def kr_account_note(d):
    """12-25 1739: 선물형(골드선물 등)도 'IRP 가능'으로 줘 틀린 사실이 초안에 들어감. 퇴직연금은 파생상품 위험평가액 40% 초과 상품 불가."""
    t = f"{d.get('name') or ''} {d.get('index') or ''}"
    if re.search(r"레버리지|인버스|2X|leverage|inverse", t, re.I):
        return "국내 상장 ETF지만 레버리지·인버스라 연금저축·IRP에서는 살 수 없음(ISA는 가능)"
    if "선물" in (d.get("name") or ""):
        return "국내 상장 선물형 ETF라 ISA·연금저축에서는 살 수 있지만 IRP(퇴직연금)에서는 살 수 없음"
    return "국내 상장 ETF라 ISA·연금저축·IRP 계좌로도 살 수 있음"


def ticker_facts(ticker, d, ea, today_label):
    code = ticker.replace(".KS", "")
    overseas = ea._is_overseas_listed(d)
    r = d.get("returns") or {}
    rets = ", ".join(f"{k} {_pct(v)}" for k, v in r.items() if _pct(v))
    cagr = d.get("cagr")
    if short_history(d):
        cagr = None          # 12-02 1136: 상장 1년이 안 된 ETF의 '연평균'은 몇 달 수익을 1년으로 늘린 숫자라 뺌(기간 수익률만)
    divs = "; ".join(f"{x.get('date')} {x.get('val')} (직전 대비 {x.get('change', '-')})" for x in d.get("div_history") or [])
    lines = [f"[{code} - {d.get('name', code)}]",
             _line("상장", f"{d.get('listing') or ('해외 상장' if overseas else '국내 상장')}"
                          + (f", 상장일 {d['inception_date']}" if d.get("inception_date") not in _EMPTY else "")),
             _line("운용사", d.get("issuer")),
             _line("투자 대상 설명(운용사 원문 요약, 영어면 뜻만 옮길 것)", (d.get("description") or "")[:220] or None),
             # 12-08 498400: #743이 기초지수를 받아도 이 줄이 없어 작가에게 안 감(국내 ETF 설명은 '정보 없음') → 국내만 지수 이름 그대로
             _line("기초지수(운용사 공시 이름 그대로 - 지수의 운용 방식은 이 자료에 없음)", d.get("index") if not overseas else None),
             _line("운용보수(연)", d.get("expense_ratio")),
             # 12-10 1316: 파킹형은 성격 줄이 없어 작가가 이름에서 '단기채에 투자' 등을 지어냄 → 이름으로 본 분류와 '자료에 없음'을 같이 줌
             _line("상품 분류(기초지수·이름으로 본 것)", "초단기 금리 연동(파킹형). 담는 자산(채권·예금 종류, 만기)과 금리 반영 방식은 이 자료에 없음"
                   if re.search(r"CD.{0,3}금리|KOFR|SOFR|머니마켓|MMF|단기금리|초단기", f"{d.get('name') or ''} {d.get('index') or ''}", re.I) else None),
             _line("순자산(규모)", d.get("aum_str")),
             _line(f"기간별 수익률({d.get('price_date') or today_label} 기준, 배당(분배금) 재투자 기준)", rets or None),
             _line(cagr_label(d), f"{cagr * 100:.1f}%" if isinstance(cagr, (int, float)) else None),
             _line(f"최대 낙폭({_mdd_window(d)}, 고점 대비 가장 크게 떨어진 정도)", d.get("mdd")),
             _line("최대 낙폭의 경과(코드 계산 - 장기 보유 판단 기준)", _mdd_story(d.get("mdd_detail"))),
             _line("배당 주기", d.get("div_cycle")),
             _line("최근 배당수익률(최근 1년 배당 ÷ 현재 가격)", d.get("yield") if not (code.isdigit() and _num(d.get("yield")) == 0) else None),
             # 11-09: 날짜별 4건을 주자 작가가 본문에 그대로 나열해 교열 '날짜별 숫자 줄글 나열'에 막힘(VOO 3번) → 이름표로 막음
             # 11-11(6-10): 이름표의 명령('나열하지 말고 …로 설명')은 검토가 규칙으로 읽음 → 사실만 남기고 안내는 ANALYSIS_RULES(작가 전용)로
             _line("최근 배당 내역(지급일 금액, 직전 대비 증감 - 날짜별 값은 카드·표에 이미 들어감)", divs or None),
             # 11-10 VOO 고정 시험 8: '이 문장 그대로 인용'을 사실 검증이 규칙으로 읽어, 같은 뜻을 다듬어 쓴 문장을 '중요'로 잡음(원칙 10) → 명령 뺌
             _line("배당 변화 결론(코드가 위 내역으로 계산)", d.get("dividend_stability_desc")),
             _line("배당 같은 시기 비교(코드 계산 - 회차마다 오르내리는 배당의 추세를 1년 전 같은 시기와 비교한 값. "
                   "'줄어든 적 N회'는 직전 회차보다 줄어든 회차 수. 배당이 늘거나 준 이유는 이 자료에 없음)", d.get("dividend_yoy") or None),
             # 11-10 점검: 코드는 '최근 1년 합계 ÷ 그 전 1년 합계'(1년 변화)인데 '연평균 배당 증가율'로 쓰라고 해서 VOO 글이 '장기 연평균'으로 씀
             _line("최근 1년 배당 합계 증가율(그 전 1년 합계 대비, 코드 계산 - 여러 해 평균이 아니라 한 해 변화)", d.get("dividend_growth_rate")),
             _line("1,000만 원을 한 번에 넣었다면(배당(분배금) 재투자 기준)", d.get("simulated_result")),
             _line("환율 영향", d.get("fx_exposure")),
             # 11-25: 계좌 사실을 '꼭 넣을 내용'으로 줘서 모든 글에 같은 문단 + 검토가 빼면 '누락' 지적(823) → 선택으로 밝힘(원칙 L1·L13)
             _line("계좌(이 글의 주제가 아니면 빠져도 누락 아님)", ea.OVERSEAS_ACCOUNT_NOTE if overseas else kr_account_note(d)),
             ]
    # 세금: 코드가 직접 계산(가정을 이름표에 붙인다)
    y = _num(d.get("yield"))
    _cc = not overseas and "커버드콜" in f"{d.get('name', '')} {d.get('index', '')}"
    if "커버드콜" in f"{d.get('name', '')} {d.get('index', '')}":     # 12-08 1247: 지수 이름만으론 '무엇에 투자하나' [누락]
        lines.append("- 커버드콜 뜻(일반 원리): 주식(또는 지수)을 담고 그 주식의 콜옵션을 팔아 옵션 프리미엄을 받는 방식. 주가가 크게 오르면 "
                     "일정 수준 위의 상승분은 옵션을 산 쪽에 넘어가고, 내릴 때는 받은 프리미엄만큼만 덜 내림. 상품 이름의 '타겟 ○%'·'위클리' 같은 말의 "
                     "구체 방식(옵션을 파는 비율·만기)은 이 자료에 없음 - 지어내지 말 것")
    if y and y > 0 and _cc:   # 12-08 498400: 국내 커버드콜 분배금은 옵션 프리미엄분 비과세·주식 배당분만 과세, 비중은 달마다 공지
        lines.append(f"- 분배금 세금: 커버드콜 분배금 중 옵션 프리미엄에서 나온 몫은 비과세, 주식 배당에서 나온 몫만 배당소득세 15.4%. "
                     "과세되는 비중은 달마다 운용사가 공지하고 이 자료에는 없음 - 세금 금액을 계산해 쓰지 말 것")
    elif y and y > 0:
        div = 100_000_000 * y / 100
        rate = ea.TAX_US_DIVIDEND_WITHHOLDING if overseas else ea.TAX_DOMESTIC_DIVIDEND
        lines.append(f"- 배당 세금 예시(코드 계산): 투자금 1억 원 × 배당수익률 {y:.2f}% = 연 배당 {_won(div)} → "
                     f"세금 {_won(div * rate)}({'미국 원천징수 15%' if overseas else '배당소득세 15.4%'})")
    gain = 10_000_000
    if overseas:
        cg = max(0, gain - ea.OVERSEAS_CG_DEDUCTION) * ea.TAX_OVERSEAS_CAPITAL_GAINS
        lines.append(f"- 매매차익 세금 예시(코드 계산): 한 해 이익 1,000만 원이면 연 250만 원 공제 후 22% → 양도소득세 {_won(cg)}"
                     "(다음 해 5월 직접 신고, 해외 주식 이익·손실은 합산해서 계산)")
    elif kr_equity_tax_free(d):     # 12-02: 국내 주식형에 해외지수 세금을 쓰던 것(1136 반도체 ETF)
        lines.append("- 매매차익 세금: 국내 주식형 ETF라 매매차익은 비과세" + (", 분배금 세금은 위 줄" if _cc else ", 분배금(배당)만 배당소득세 15.4%"))
    elif str(d.get("fx_exposure", "")).startswith("있음 (국내 상장이지만 해외 자산"):
        lines.append(f"- 매매차익 세금 예시(코드 계산): 국내 상장 해외지수 ETF는 한 해 이익 1,000만 원이면 15.4% → {_won(gain * ea.TAX_DOMESTIC_DIVIDEND)}"
                     f", ISA(일반형)라면 200만 원 공제 후 9.9% → {_won(max(0, gain - ea.ISA_TAX_FREE_LIMIT) * ea.ISA_SEPARATE_TAX)}")
    # 그 밖(국내 채권형·파생형·분류 모름)은 매매차익 세금 예시를 넣지 않는다 - 틀린 예시보다 없는 게 낫다
    # 금융소득종합과세: 세금 가이드 자료에는 있는데 분석 글 자료에 없어서, 작가가 맞게 써도 '자료에 없음'으로 지적됨(2026-11-07 VOO)
    lines.append("- 금융소득종합과세: 이자·배당 등 금융소득이 한 해 2,000만 원을 넘으면 넘는 부분은 다른 소득과 합쳐 과세"
                 + (" (해외 ETF 배당도 포함, 해외 ETF 매매차익(양도소득)은 포함 안 됨)" if overseas
                    else " (국내 상장 해외지수 ETF 매매차익은 배당소득으로 잡혀 포함됨)"
                    if str(d.get("fx_exposure", "")).startswith("있음 (국내 상장이지만 해외 자산") else ""))
    fee = d.get("fee_impact_100m_10y")
    if fee not in _EMPTY:
        lines.append(f"- 보수 차이 예시(코드 계산, 수익률 0% 가정 - 보수만 비교): 운용보수가 0.1%p 더 높은 ETF와 비교하면 1억 원을 10년 둘 때 차이 "
                     f"{str(fee).split('(')[0].strip()}")
    return "\n".join(l for l in lines if l)


def previous_facts(previous_analyses):
    out = []
    for code, a in (previous_analyses or {}).items():
        prev = a.get("previous")
        if not prev:
            continue
        past = next((v for k, v in (prev.get("etf_data") or {}).items() if code in k and isinstance(v, dict)), None)
        if not past:
            continue
        one = (past.get("returns") or {}).get("1년")
        out.append(f"- {code} 지난 분석({prev.get('date_display')}): 배당수익률 {past.get('yield', '-')}, "
                   f"최대 낙폭 {past.get('mdd', '-')}, 1년 수익률 {_pct(one) or '-'} → 오늘 값과 비교해 무엇이 달라졌는지 설명")
    return ("[지난 분석과 비교]\n" + "\n".join(out) + "\n") if out else ""


def _closes(ticker):
    """5년 일별 종가(시간대 없이 날짜만). 실패하면 None."""
    try:
        if ticker.endswith(".KS"):
            from ondo import kr_prices
            from datetime import datetime, timedelta
            c = kr_prices.load(ticker[:-3], (datetime.now() - timedelta(days=365 * 5 + 10)).strftime("%Y-%m-%d"))["Close"]
        else:
            import yfinance as yf
            c = yf.Ticker(ticker).history(period="5y")["Close"]
        c = c.dropna()
        if getattr(c.index, "tz", None) is not None:
            c.index = c.index.tz_localize(None)
        c.index = c.index.normalize()
        return c if len(c) > 60 else None
    except Exception as e:
        print(f"ℹ️ 비교용 가격 못 받음({ticker}): {type(e).__name__}")
        return None


def same_period_block(etf_list, closes=None):
    """ETF들을 '같은 기간'으로 맞춰 비교(2026-11-07). 상장일이 달라 CAGR을 직접 비교할 수 없어서 비교 글의 핵심이 비었다.
    12-02 1136: 3종 비교에서 앞 둘만 비교해 셋째가 빠짐 → 최대 3개를 모두 자료가 있는 기간으로. 그 기간이 너무 짧으면(막 상장한 상품) 앞 둘로.
    closes: {티커: 종가 시리즈}(시험용). 반환: 사실 자료 글(못 만들면 '')."""
    import pandas as pd
    tickers = list(dict.fromkeys(etf_list))[:3]
    if len(tickers) < 2:
        return ""
    closes = closes or {t: _closes(t) for t in tickers}
    tickers = [t for t in tickers if closes.get(t) is not None]
    if len(tickers) < 2:
        return ""
    # 12-17 IVV vs 360750: 달러 상장(야후)과 원화 상장(FDR) 값을 그대로 견줘 5년 +61.7% vs +78.0% 격차에 환율이 섞였고
    # '이 차이를 만든 구조를 풀이'하라는 지시가 거짓 원인을 쓰게 함 → 섞이면 달러 쪽을 원/달러 환율로 원화 환산, 못 하면 경고
    kr = [t for t in tickers if t.endswith((".KS", ".KQ"))]
    fx_note, fx_fail = "", False
    if kr and len(kr) < len(tickers):
        fx = closes.get("KRW=X") if "KRW=X" in closes else _closes("KRW=X")
        if fx is not None:
            for t in tickers:
                if t not in kr:
                    closes[t] = closes[t] * fx.reindex(closes[t].index).ffill()
            fx_note = (" 해외 상장(" + ", ".join(t for t in tickers if t not in kr)
                       + ")은 달러 가격에 그날 원/달러 환율을 곱해 원화로 바꾼 값(환율 변화 포함 - 같은 원화 기준).")
        else:
            fx_fail = True
            fx_note = (" 주의: 해외 상장은 달러, 국내 상장은 원화 기준이라 두 숫자의 차이에 환율 변화가 섞여 있음 -"
                       " 같은 기준처럼 견주거나 차이의 원인을 담은 것·전략·보수로 풀이하지 말 것.")
    df = pd.DataFrame({t: closes[t] for t in tickers}).dropna()
    if len(df) < 120 and len(tickers) > 2:
        return same_period_block(tickers[:2], closes)
    if len(df) < 120:
        return ""
    start, end = df.index[0], df.index[-1]
    years = max((end - start).days / 365.25, 0.1)
    n_word = "두" if len(tickers) == 2 else f"{len(tickers)}개"
    lines = [f"[같은 기간 비교 - 코드 계산, {n_word} ETF 모두 자료가 있는 {start:%Y-%m-%d}~{end:%Y-%m-%d}(약 {years:.1f}년), 배당(분배금) 재투자 기준. "
             "연평균(CAGR) 대신 이 숫자로 비교하세요." + fx_note + "]"]
    for t in tickers:
        c = df[t]
        tot = c.iloc[-1] / c.iloc[0] - 1
        mdd = (c / c.cummax() - 1).min()
        # 12-17: 연평균 줄을 주면서 '쓰지 말라'고 하면 작가가 씀(1530·1558 재발 2번) - 아예 안 줌
        lines.append(f"- {t}: 이 기간 수익률(분배금 재투자) {tot * 100:+.1f}%, 이 기간 최대 낙폭 {mdd * 100:.1f}%")
    wins, detail, ties = {t: 0 for t in tickers}, [], 0
    for y in sorted(set(df.index.year)):
        sub = df[df.index.year == y]
        if len(sub) < 60:          # 너무 짧은 해(시작·끝 연도 일부)는 빼서 공정하게
            continue
        prev = df[df.index.year < y]      # 12-23: 그 해 첫 거래일이 아니라 전년도 말 종가부터(첫날 움직임이 빠져 네이버·운용사 숫자와 어긋났음)
        base = prev.iloc[-1] if len(prev) else sub.iloc[0]
        r = {t: sub[t].iloc[-1] / base[t] - 1 for t in tickers}
        top = sorted((round(v * 100, 1) for v in r.values()), reverse=True)
        if top[0] == top[1]:       # 12-17: 15.8% 대 15.8%를 한쪽 승으로 셈(1558) - 소수 첫째 자리까지 같으면 비김
            ties += 1
        else:
            wins[max(r, key=r.get)] += 1
        detail.append(f"{y}년 " + " / ".join(f"{t} {r[t] * 100:+.1f}%" for t in tickers))
    if detail:
        lines.append(f"- 해마다 비교(그 해 수익률, 전년도 말 대비·분배금 재투자): " + "; ".join(detail) + " → "
                     + ", ".join(f"{t}가 가장 많이 오른 해 {wins[t]}번" if len(tickers) > 2 else f"{t}가 더 오른 해 {wins[t]}번" for t in tickers)
                     + (f", 비긴 해 {ties}번" if ties else ""))
    if len(tickers) > 2:
        wk = df.resample("W-FRI").last().pct_change().dropna()
        if len(wk) >= 30:
            from itertools import combinations
            lines.append("- 주간 수익률 상관계수(-1~+1, 1에 가까우면 거의 같이 움직임): "
                         + ", ".join(f"{x}·{y} {wk[x].corr(wk[y]):.2f}" for x, y in combinations(tickers, 2)))
        return "\n".join(lines)
    a, b = tickers
    wk = df.resample("W-FRI").last().pct_change().dropna()
    if len(wk) >= 30:
        corr = wk[a].corr(wk[b])
        lines.append(f"- 주간 수익률 상관계수 {corr:.2f}(-1~+1, 1에 가까우면 거의 같이 움직임 - 둘 다 가지고 있어도 흔들림을 나누는 효과가 작다는 뜻)")
        gap = abs((df[a].iloc[-1] / df[a].iloc[0]) - (df[b].iloc[-1] / df[b].iloc[0])) * 100
        # 쌍둥이 상품(같은 지수를 따르는 운용사만 다른 상품 등): 11-08 TIGER vs ACE S&P500 - 5년 가격 차이 0.6%p, 상관계수 1.00인데
        # '수익을 중시하면 A, 낙폭을 중시하면 B' 틀을 억지로 씌워 "미세하게라도 높은…" 같은 억지 문장이 나옴
        # 상관계수는 '같은 방향'만 본다 - 1.5배·2배로 움직이는 상품도 1.00이 나와서(시험에서 발견) 흔들림 크기 비율도 본다
        vol_ratio = float(wk[a].std() / wk[b].std()) if wk[b].std() else 0
        if corr >= TWIN_CORR and gap < TWIN_GAP and 1 / TWIN_VOL <= vol_ratio <= TWIN_VOL:
            lines.append(f"- {TWIN_MARK}: 같은 기간 수익률(분배금 재투자) 차이 {gap:.1f}%p, 상관계수 {corr:.2f} → 두 ETF는 거의 같이 움직였다. "
                         "이런 경우 수익률·낙폭의 작은 차이보다 보수·분배금 같은 비용 차이가 실제 차이가 될 수 있다(자료에 값이 있는 항목만 비교).")
            return "\n".join(lines)
    # 12-08 1247: 판단 기준 ↔ 정리 되풀이 진동 4번째(854·884·884·1247) - 나라 글(7a20a3f)처럼 머리 숫자와 판단 기준 줄을 코드가 준다.
    # 판단 기준은 도입 숫자를 다시 쓰지 않고 두 숫자의 '차이'로만(884 4차: 같은 숫자면 lint 되풀이 ↔ 사실 검증 누락 진동)
    ta, tb = (df[x].iloc[-1] / df[x].iloc[0] - 1 for x in (a, b))
    ma, mb = ((df[x] / df[x].cummax() - 1).min() for x in (a, b))
    lines.insert(1, f"[이 비교의 답 - 도입 첫 문단에 한 번] 같은 기간 수익률(분배금 재투자) {a} {ta * 100:+.1f}% vs {b} {tb * 100:+.1f}%, "
                    f"최대 낙폭 {ma * 100:.1f}% vs {mb * 100:.1f}% - "
                    + ("통화 기준이 달라 차이의 원인을 풀이하지 말 것(환율이 섞임)" if fx_fail else "기획 첫 섹션은 이 차이를 만든 구조(담은 것·전략·보수)를 풀이"))
    up, dn = (a, b) if ta >= tb else (b, a)
    # 12-13 1460: 덜 오른 쪽이 낙폭도 더 컸으면 맞바꿈이 없음 - '덜 받고 덜 내림' 조건문이 틀려 사실 검증이 오락가락(넣으면 '자료와 다름', 빼면 '누락')
    trade = (ma if dn == a else mb) > (mb if dn == a else ma)
    lines.append(f"- [판단 기준 - 본문 섹션 하나에 한 번, 정리에는 쓰지 말 것, 도입의 수익률·낙폭 숫자는 다시 쓰지 말 것] "
                 f"같은 기간 {dn}는 {up}보다 {abs(ta - tb) * 100:.1f}%p 덜 올랐고 최대 낙폭은 {abs(ma - mb) * 100:.1f}%p "
                 + ("작았음" if trade else "컸음")
                 + (" → 고를 때 볼 것: 오른 장에서 덜 받은 몫과 내린 장에서 덜 내린 몫 중 어느 쪽을 중요하게 보는가(숫자는 이 줄의 두 차이만)" if trade else
                    f" → 이 기간에는 {up}가 오름·낙폭 모두 앞서 맞바꿈이 없었음. 고를 때 볼 것: 이 차이가 기간이 바뀌어도 이어질지, 보수·세금 차이(숫자는 이 줄의 두 차이만)"))
    return "\n".join(lines)


TWIN_CORR, TWIN_GAP, TWIN_VOL = 0.98, 5.0, 1.1
TWIN_MARK = "두 ETF 움직임 비교(코드 계산)"


def is_twin(facts_text):
    """같은 기간 비교 자료에 '거의 같이 움직임' 줄이 있으면 쌍둥이 비교 글(필수 질문을 바꾼다)."""
    return TWIN_MARK in (facts_text or "")


def _won_amount(text):
    """'7,188억', '1,234백만', '3.2조' → 원 단위 숫자. 못 읽으면 None."""
    m = re.search(r"([\d,.]+)\s*(조|억|백만|만)?", str(text or ""))
    if not m:
        return None
    try:
        v = float(m.group(1).replace(",", ""))
    except ValueError:
        return None
    return v * {"조": 1e12, "억": 1e8, "백만": 1e6, "만": 1e4}.get(m.group(2) or "", 1)


# 쌍둥이 비교에서 빼는 줄: 상장일 기준 CAGR(같은 기간 비교와 숫자가 둘이라 혼란 - 11-08 '연평균 수익률 두 기준'), 가정 예시(0.1%p)
# 11-08 재시험 4: 종목마다 붙은 세금 예시·계좌·종합과세 줄이 남아 있어 작가가 '같다' 한 문장 대신 세금 계산을 길게 씀('중요' 3번) →
# 쌍둥이일 때는 이 줄들도 빼고, [두 ETF를 고를 때 남는 차이]의 '세금·계좌 조건이 같다' 한 줄만 남긴다.
_TWIN_DROP = re.compile(r"^- ((?:상장 이후|최근 5년) 연평균 수익률|연평균 수익률\(CAGR|보수 차이 예시\(코드 계산[^)]*\): 운용보수가 0\.1%p|매매차익 세금 예시|배당 세금 예시|"
                        r"금융소득종합과세|계좌:)")


_CAGR_LINE = re.compile(r"^- ((?:상장 이후|최근 5년) 연평균 수익률|연평균 수익률\(CAGR|보수 차이 예시\(코드 계산[^)]*\): 운용보수가 0\.1%p)")


def compare_basics_block(pair, cache):
    """12-08 1247 3차: 쌍둥이가 아닌 비교에서 ① 종목별 '0.1%p 더 높은 ETF' 가정 예시 두 개를 작가가 서로 견줘 '10년간 약 2만 원 차이'를 지어냄
    ② 기초지수가 다른데 기획·작가가 '같은 지수인데'로 씀(사실 검증 치명) → 실제 보수 차이와 '지수가 다름'을 코드가 한 줄씩 준다."""
    lines = ["[두 ETF의 기본 차이 - 코드 계산]"]
    ds = [(t.replace(".KS", ""), cache.get(t) or {}) for t in pair[:2]]
    (na, da), (nb, db) = ds
    fa, fb = _num(da.get("expense_ratio")), _num(db.get("expense_ratio"))
    if fa is not None and fb is not None and fa != fb:
        ca, cb = 10_000_000 * fa / 100, 10_000_000 * fb / 100
        lines.append(f"- 운용보수의 실제 차이(코드 계산): 1,000만 원을 1년 두면 보수 {na} 약 {ca:,.0f}원, {nb} 약 {cb:,.0f}원 → 차이 약 {abs(ca - cb):,.0f}원"
                     f"(10년이면 약 {abs(ca - cb) * 10:,.0f}원, 수익 재투자 효과 제외)")
    ia, ib = da.get("index"), db.get("index")
    # 12-17 IVV vs 360750: 해외 상장의 'index'는 야후 분류(Large Blend 등)라 지수가 아님 → '지수 다름' 거짓 줄.
    # 해외 상장이 끼면 다름을 말하지 않고, 국내 쪽 지수 이름이 해외 쪽 이름·설명에 있으면 같은 지수라고 준다.
    if "해외 상장" in (da.get("listing"), db.get("listing")):
        def _n(x):
            return re.sub(r"[^0-9a-z가-힣]", "", str(x or "").lower())
        for (n1, d1), (n2, d2) in (((na, da), (nb, db)), ((nb, db), (na, da))):
            if d1.get("listing") == "국내 상장" and d2.get("listing") == "해외 상장" and d1.get("index") not in _EMPTY:
                key = _n(d1["index"])
                if len(key) >= 4 and key in _n(f"{d2.get('name')} {d2.get('description')}"):
                    lines.append(f"- 기초지수: 두 ETF 모두 '{d1['index']}'(국내 상장 {n1}의 기초지수, 해외 상장 {n2}의 운용사 설명에 같은 지수 이름)"
                                 " - 차이는 지수가 아니라 상장 시장·통화·보수·세금")
    elif ia not in _EMPTY and ib not in _EMPTY and ia != ib:
        lines.append(f"- 기초지수가 다름: {na}는 '{ia}', {nb}는 '{ib}' - 두 ETF가 '같은 지수'를 따른다고 쓰지 말 것")
    return "\n".join(lines) if len(lines) > 1 else ""


def twin_choice_block(etf_list, cache, ea):
    """거의 같이 움직이는 두 ETF에서 실제로 남는 차이를 코드가 계산(2026-11-08 운용사 비교 재시험: 자료에 없던 '추적오차·호가·
    총보수 비율'을 작가가 확인 기준으로 지어내 '중요' 3개). 보수의 실제 원화 차이·하루 거래대금·세금 조건이 같은지."""
    a, b = etf_list[:2]
    da, db = cache.get(a) or {}, cache.get(b) or {}
    na, nb = a.replace(".KS", ""), b.replace(".KS", "")
    lines = ["[두 ETF를 고를 때 남는 차이 - 코드 계산. 추적오차·호가 차이·기타 비용 자료는 없음]"]
    fa, fb = _num(da.get("expense_ratio")), _num(db.get("expense_ratio"))
    if fa is not None and fb is not None:
        ca, cb = 10_000_000 * fa / 100, 10_000_000 * fb / 100
        lines.append(f"- 운용보수의 실제 차이(코드 계산): 1,000만 원을 1년 두면 보수 {na} 약 {ca:,.0f}원, {nb} 약 {cb:,.0f}원 → 차이 약 {abs(ca - cb):,.0f}원"
                     f"(10년이면 약 {abs(ca - cb) * 10:,.0f}원, 수익 재투자 효과 제외)")
    ta, tb = _won_amount(da.get("trade_value")), _won_amount(db.get("trade_value"))
    if ta and tb:
        big, small = (na, nb) if ta >= tb else (nb, na)
        lines.append(f"- 하루 거래대금(전일, 네이버 증권): {na} {da.get('trade_value')}원, {nb} {db.get('trade_value')}원 → {big}이 약 {max(ta, tb) / min(ta, tb):.1f}배(코드 계산)"
                     "  · 일반 원리: 거래가 많은 쪽이 사고팔 때 원하는 가격에 체결되기 쉬운 편(이 자료에 호가 차이 숫자는 없음)")
    if da.get("listing") and da.get("listing") == db.get("listing"):
        same_idx = da.get("index") not in _EMPTY and da.get("index") == db.get("index")
        lines.append(f"- 세금·계좌 조건: 두 ETF 모두 {da.get('listing')}" + (f"이고 기초지수({da.get('index')})가 같아" if same_idx else "이라")
                     + " 세금 계산 방식과 쓸 수 있는 계좌가 같다 → 세금은 두 ETF를 가르는 기준이 아님(세금 섹션을 따로 만들지 말고 한 문장으로)")
    return "\n".join(lines) if len(lines) > 1 else ""


def _mdd_window(d):
    y = d.get("cagr_years")
    return f"상장 이후 약 {y:.1f}년" if isinstance(y, (int, float)) and y < 4.9 else "최근 5년"


def short_history(d):
    """12-02 1136: 잰 기간이 1년이 안 되면 연평균(CAGR)·5년 시뮬레이션을 내지 않는다(몇 달 수익을 늘려 부풀림)."""
    y = d.get("cagr_years")
    return isinstance(y, (int, float)) and y < 1


def cagr_label(d):
    """연평균 수익률 이름표. 11-10: 코드는 최근 5년 자료(5년이 안 되면 있는 만큼)로 CAGR을 재는데 이름표가 '상장 이후(2010-09-07부터)'여서
    VOO 글이 '상장 이후 연평균 11.7%'라고 잘못 씀(실제는 최근 5년). 잰 기간을 그대로 이름표에 쓴다."""
    y = d.get("cagr_years")
    if isinstance(y, (int, float)) and y >= 4.9:
        return "최근 5년 연평균 수익률(CAGR, 배당(분배금) 재투자 기준 - 최근 5년 최대 낙폭·5년 시뮬레이션과 같은 기간)"
    if isinstance(y, (int, float)) and y > 0:
        return (f"상장 이후 연평균 수익률(CAGR, 약 {y:.1f}년치 자료" + (f" - {d['inception_date']} 상장" if d.get("inception_date") not in _EMPTY else "")
                + ", 배당(분배금) 재투자 기준. 기간이 다른 ETF와 직접 비교 금지)")
    return "연평균 수익률(CAGR, 배당(분배금) 재투자 기준. 기간이 다른 ETF와 직접 비교 금지)"


def fact_sheet(etf_list, cache, ea, macro, news, drawer_html, today_label, previous_analyses=None):
    parts = ["[사실 자료 - 종목 데이터. 항목 이름표의 기간·단위·기준을 그대로 지켜서 쓰세요]"]
    parts += [ticker_facts(t, cache[t], ea, today_label) for t in etf_list if t in cache]
    # 11-10 VOO 고정 시험 5: '1,000만 원을 한 번에 넣었다면 1,741만 원'(실제 가격)과 시뮬레이션 상자의 'CAGR로 5년 → 약 1,739만 원'을
    # 둘 다 써서 '거의 같은데 다른 숫자'로 독자 편집 '중요'. 상자가 서랍에 있으면 같은 뜻의 자료 줄은 뺀다(숫자는 한 기준만 - 원칙 12).
    if any("scenario" in str(k) for k in (drawer_html or {})):
        parts = ["\n".join(l for l in p.split("\n") if not l.startswith("- 1,000만 원을 한 번에 넣었다면")) for p in parts]
    if len(etf_list) >= 2:
        pair = [t for t in etf_list if t in cache][:3]       # 12-02: 3종 비교도 셋 다(1136)
        parts.append(same_period_block(pair))
        # 12-08 1247: 쌍둥이가 아닌 비교에도 종목별 CAGR(2.0년 vs 5년)이 남아 작가가 한 문장에 나란히 씀(사실 검증 '중요' 2판 연속, R13)
        # → 같은 기간 비교가 있으면 종목별 연평균 줄은 뺀다(같은 기간 숫자만)
        if "[같은 기간 비교" in (parts[-1] or ""):
            parts[1:-1] = ["\n".join(l for l in p.split("\n") if not _CAGR_LINE.match(l)) for p in parts[1:-1]]
            if not is_twin(parts[-1]):
                parts.append(compare_basics_block(pair, cache))
        if is_twin(parts[-1]):    # 쌍둥이면 위 기본 차이 줄은 안 붙어 parts[-1]이 같은 기간 비교 그대로
            parts[1:-1] = ["\n".join(l for l in p.split("\n") if not _TWIN_DROP.match(l)) for p in parts[1:-1]]
            parts.append(twin_choice_block(pair, cache, ea))
    parts.append(previous_facts(previous_analyses))
    # 비교 글에는 오늘 시장 수치를 주지 않는다 - 11-08 운용사 비교에서 '공포 지수 22(극단적 공포)'가 "나눠서 사라·환헤지 섞어라" 같은
    # 지어낸 투자 조언을 끌어냄(사실 '치명'·'중요' 3개, 정책 '치명'). 두 상품 비교에 필요한 숫자가 아니다.
    # 11-10 오후: 10년물 금리도 뺌 - VOO 글 '금리 4.864% 같은 지표는 자산 배분 판단에 직결' 일반론(백로그 6-7), 환율 글에서도 같은 문제.
    # 11-10 사람 읽기(VOO ?p=251): 공포·탐욕 지수가 '총 자산과 보수를 함께 고려해야' 같은 상관없는 일반론 문단을 끌어냄 → 단일 분석에서도 뺌.
    if len(etf_list) < 2:
        parts.append(f"[오늘 시장 수치 - 이 ETF 설명과 직접 관련 있을 때만 쓰기]\n"
                     f"- 원/달러 환율 {macro.get('usd_krw')}")
    # 11-12 사람 읽기(VOO ?p=251, 백로그 35): 뉴스는 제목만 있어 쓸 수 있는 사실이 없음 → 작가가 'IDNFinancials 보도에서도 … 분석이
    # 이어졌습니다' 같은 뜻 없는 문장을 만듦(11-07 TradingKey도 같은 꼴). 분석·비교 글의 가치는 코드 계산 숫자라 본문 자료에서 뺀다.
    # 기사 링크는 글 끝 출처 상자(closing_html)에 그대로 남는다.
    vis = []
    for sid, h in (drawer_html or {}).items():
        t = re.sub(r"\s+", " ", re.sub(r"<(script|style)[^>]*>.*?</\1>|<[^>]+>", " ", h, flags=re.S)).strip()
        if t:
            vis.append(f"- {sid}: {t[:700]}")
    if vis:
        parts.append("[시각 자료에 담긴 숫자 - 기획이 고른 자료는 본문에 그대로 들어가니, 그 자료를 해석할 때 이 숫자를 쓰세요]\n" + "\n".join(vis))
    return "\n\n".join(p for p in parts if p)


# 종목 분석 글이 꼭 답해야 할 질문(순서·제목·관점은 자유). 사실 검증 담당이 빠졌는지 확인한다.
MUST_ANSWER = {
    "analysis": ["이 ETF는 무엇에 투자하나(추종 대상·구성)", "기간별 수익과 최대 낙폭은 어땠나",
                 "배당은 얼마나, 어떻게 변했나", "한국 투자자가 부담하는 비용·세금·환율 영향은",
                 "비슷한 상품과 비교해 무엇이 다른가(비교 자료가 있을 때)"],
    "comparison": ["두 ETF는 각각 무엇에 투자하나", "같은 기간 수익과 낙폭은 어떻게 달랐나", "보수·배당 차이는",
                   "한국 투자자 기준 세금·계좌·환율 차이는",
                   # '적합하다'는 금지 표현이라, 검토가 그 말로 고치라고 하면 교열에서 다시 막혔다(2026-11-07) - 쓰는 모양을 정해 준다
                   "어떤 조건이면 어느 쪽 특징이 맞는지 - '적합·추천' 같은 말 없이 '○○을 중시한다면 A의 ~(숫자)가, △△을 감수할 수 있다면 "
                   "B의 ~(숫자)가 해당한다'처럼 조건과 숫자로. 본문 섹션 하나에 쓰고 정리 섹션에는 쓰지 않음(12-08 1247: 정리에 쓰면 "
                   "'정리가 본문 숫자 되풀이'와 부딪힘 - 자료에 [판단 기준] 줄이 있으면 그 줄의 차이 숫자로 같은 문단에)"],
    # 거의 같이 움직이는 두 상품(같은 지수의 다른 운용사 등) - '어느 쪽이 낫나' 틀 대신 '얼마나 같고 무엇이 다른가'(11-08)
    "comparison_twin": ["두 ETF는 각각 무엇에 투자하나",
                        "같은 기간 수익률 차이와 상관계수로 본 두 ETF가 얼마나 비슷한가(숫자로)",
                        "자료에 있는 비용 차이(보수의 실제 원화 차이 등) - 자료에 값이 없는 항목은 쓰지 말 것",
                        # 11-08 재시험: 이 질문 때문에 기획이 '계좌와 세금' 섹션을 만들고 자료에 없는 해외 ETF 세율(22%)을 씀 → 한 문장으로
                        "한국 투자자 기준 세금·계좌·환율 - 두 상품이 같으면 '두 ETF는 세금·계좌·환율 조건이 같습니다'처럼 존댓말 한 문장만(세금 섹션을 따로 만들지 말 것)",
                        "두 상품이 거의 같이 움직일 때 고를 때 확인할 숫자([두 ETF를 고를 때 남는 차이]의 보수 원화 차이·거래대금) "
                        "- '적합·추천' 없이, 억지로 차이를 만들지 말 것. 본문 섹션 하나에 쓰고 정리 섹션에는 쓰지 않음"
                        "(12-11: 1247·1303 쌍둥이에서 정리에 반복 - 일반 비교 질문에만 있던 말)"],
}
