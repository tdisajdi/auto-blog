"""교열부 1: 코드로 잡을 수 있는 실수는 AI에게 맡기지 않고 코드가 바로 고치거나 지적한다.

fix_and_check(html) → (고친 html, 남은 문제 목록, 고친 것 목록)
- 고치는 것: 제목의 "Part 3:" 번호, 마크다운 흔적(**굵게**, ## 제목, ``` 울타리), AI가 넣은 <img>,
  똑같은 문단·똑같은 문장이 두 번 나온 것(하나만 남김)
- 지적만 하는 것(고쳐쓰기 때 AI에게 전달): 금지 표현(투자 권유·근거 없는 순위·과장), N/A 언급, 표 빈칸('확인 필요' 등), 확인할 수 없는 출처,
  표 2개 이상, 너무 얇은 글, 비슷한 문장 반복, 같은 숫자를 너무 여러 번 씀, 제목(<h1>)·태그 줄 없음
- 분량은 "최소 몇 자"로 몰아붙이지 않는다. 2026-10-31 첫 글에서 4,500자 기준을 채우려고 같은 말을
  되풀이해 글이 오히려 나빠졌다. 정말 얇을 때(2,500자 미만)만 지적한다.
"""
import re

MIN_CHARS = 2500          # 이보다 짧으면 '얇은 글'. 분량을 채우라고 몰면 반복이 생겨서 낮게 둔다
HARD_MIN_CHARS = 2200     # 11-19: 2,200~2,500자는 [참고](안 막음), 2,200자 미만만 막음 - 보수 가이드가 되풀이 줄이다 2,446자로 막힌 일
# 투자 권유·근거 없는 순위·과장 표현: AI 검토자가 가끔 놓쳐서(2026-10-31 VOO "핵심 자산", "최저 수준") 코드가 막는다.
BANNED = [
    (r"(핵심|주력|필수)\s*자산", "투자 권유처럼 읽힘('핵심/주력 자산') - 특징을 사실로만 설명"),
    (r"(매수|투자)(하기)?\s*(적기|좋은\s*시점|적절한\s*시점)", "매수 시점 판단 - 판단 기준만 설명"),
    (r"추천(합니다|드립니다|드려요)|권장(합니다|드립니다)", "추천·권장 표현 - 조건과 사실로 설명"),
    # 11-08 운용사 비교: '거래대금 차이를 기준으로 결정하는 것이 적절합니다' → 정책 담당 '중요'(선택 유도)
    (r"(것이|게|편이)\s*(적절|바람직|현명)(합니다|하다|해요)", "선택을 권하는 판단 - '○○을 중시한다면 A의 숫자가 해당한다'처럼 조건과 숫자로"),
    (r"적합(합니다|한\s*(상품|자산|선택|ETF))", "'적합하다'는 판단 - 어떤 조건의 사람에게 어떤 특징이 맞는지 사실로"),
    (r"월등히|압도적|우월|최고의|업계\s*최저|(최저|최고)\s*수준", "근거 없는 순위·과장 - 비교 대상과 숫자로"),
    (r"무조건|반드시\s*(오른|상승|수익)|확실한\s*수익", "단정·수익 보장 표현"),
    # 11-08 운용사 비교 한 줄 정리 "…확인해 선택하세요" - 지난 임시글 172개에 돌려 이 경우만 걸림(엉뚱한 것 0)
    (r"(선택|매수|매도|구매|투자|가입)하세요|고르세요|사세요|파세요|담으세요", "독자에게 행동을 지시하는 권유 - '~를 확인하는 기준이 된다'처럼"),
    # 11-11: 계좌 사실 문장의 명령조('…ETF를 사야 합니다')를 고친 뒤에도 VOO FAQ에 '국내 상장 ETF를 활용해야 합니다'가 남음(정책 담당은 판마다 놓침)
    # 지난 임시글에 돌려 40곳 - 거의 모두 계좌 조건 문장. '~로 받을 수 있다/가능하다'처럼 사실로.
    (r"(선택|매수|활용|가입|구매)해야\s*(합니다|한다|해요)", "행동을 요구하는 꼴 - '국내 상장 ETF로 받을 수 있다/가능하다'처럼 사실로"),
    # 자료는 보통 최근 10년 안팎이라 '역대'라고 단정할 수 없다(2026-11-03 1인가구 글 제목 "역대 최고")
    # 11-08 에너지: 예시('최근 10년 중')를 그대로 따라 써서 자료에 없는 기간을 지어냄('치명') → 예시 대신 '자료의 기간'만, 기사 표현은 따옴표 인용
    (r"(역대|사상)\s*(최고|최저|최대|최소|최다)", "'역대/사상 최고' 단정 - 자료에 나온 기간으로만 한정하거나(기간이 자료에 없으면 쓰지 말 것), "
     "기사 표현이면 따옴표로 '…'라고 보도처럼 인용"),
]
# 11-19(백로그 15): 지난 초안 141편 마지막 판에 '폭발적·획기적·우수한'이 통과 글 5번·미통과 6번 - 드물어 막지 않고 참고 지적에 넣음
# ('가파른·급격히·대폭'은 숫자와 함께 크기를 말하는 경우가 대부분이라 뺌)
PUFFERY = ["막대한", "공고히", "정교하게", "견조한", "탄탄한", "놀라운", "엄청난", "최선의", "가장 대표적인", "폭발적", "획기적", "우수한"]
# 한국어 글에 어색하게 섞이는 말(2026-11-02 환율 글 "소구됩니다") → 참고 지적
AWKWARD = {"소구": "'소구' 대신 '관심을 끈다', '눈에 띈다' 같은 쉬운 말", "제고": "'제고' 대신 '높인다'",
           "기인": "'기인한다' 대신 '~때문이다'", "상기한": "'상기한' 대신 '앞에서 본'"}
VAGUE_SOURCES = ["외신 보도", "외신에 따르면", "전문가들은", "업계에 따르면", "관계자에 따르면", "알려졌다"]


def text_of(html):
    t = re.sub(r"<!--.*?-->", " ", html or "", flags=re.S)
    t = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", t, flags=re.S)
    # 글자 안의 꾸밈 태그(링크·굵게)는 공백 없이 떼어야 '코인리더스</a>에'가 '코인리더스 에'로 바뀌지 않는다
    # (2026-11-03: 검토 담당이 없는 띄어쓰기 오류를 지적함). 문단·표 칸 같은 구역 태그만 공백으로.
    t = re.sub(r"</?(a|strong|b|em|i|span|sup|sub|mark|u)(\s[^>]*)?>", "", t, flags=re.I)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t)).strip()


VAGUE_COMPARE = re.compile(r"유리(?!할까|한지|할지)|훨씬")      # 질문형('뭐가 유리할까')은 괜찮음


def vague_comparisons(html):
    """숫자 없이 '유리합니다·훨씬'으로 판단하는 문장(제목·소제목 제외). 11-08 연구 노트: 개선 후 막은 지적 1위가 과장·권유(27%)였고
    그 절반이 '~가 유리합니다'. 정책 담당이 지적한 문장은 모두 숫자가 없었고, 같은 문장에 숫자가 있는 조건부 비교는 통과했다."""
    body = re.sub(r"<h[1-4][^>]*>.*?</h[1-4]>", " ", html or "", flags=re.S)
    out = []
    for snt in re.split(r"(?<=[.!?])\s+", text_of(body)):      # '다'로 나누면 '…보다 훨씬'에서 잘려 숫자를 놓친다
        if VAGUE_COMPARE.search(snt) and not re.search(r"\d", snt):
            out.append(snt.strip()[:60])
    return out


def _sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?다요])\s+", text) if len(s.strip()) >= 25]


_FAQ_NUM = re.compile(r"[+-]?\d[\d,]*(?:\.\d+)?\s*(?:%p|%|만|억|조|원|달러|배|가구|건|편)?")


def _num_set(text):
    out = {re.sub(r"[\s,+]", "", x) for x in _FAQ_NUM.findall(text) if re.search(r"\d", x)}
    return {x for x in out if not re.fullmatch(r"(19|20)\d\d|\d{1,2}", x)}     # 연도·맨 한두 자리 숫자는 세지 않음


_STRONG = re.compile(r"<(strong|b)>(.*?)</\1>", re.S | re.I)
_SKIP_SEC = re.compile(r"자주\s*묻는|FAQ|정리|요약", re.I)


def _keep_section_answers(h, fixes):
    """11-20 강조 규칙(사용자 승인): 굵게는 '본문 섹션의 한 줄 답' - 섹션(h3)당 1개, 자료 숫자가 든 사실 문장만.
    도입부·자주 묻는 질문·정리 섹션의 굵게, 숫자 없는 굵게, 금지 표현이 든 굵게, 두 번째부터는 풀어 준다(글자는 그대로).
    '한 줄 정리:' 라벨과 출처 상자 제목(📌)은 건드리지 않는다."""
    parts = re.split(r"(<h3[^>]*>.*?</h3>)", h, flags=re.S | re.I)
    out, title, unwrapped = [], "", 0
    for part in parts:
        if re.match(r"<h3", part, re.I):
            title = text_of(part)
            out.append(part)
            continue
        kept = [False]
        allowed = bool(title) and not _SKIP_SEC.search(title)

        def fix(m):
            nonlocal unwrapped
            inner = m.group(2)
            plain = text_of(inner)
            if re.search(r"한\s?줄\s?(정리|요약)|📌|데이터 출처", plain):
                return m.group(0)
            ok = (allowed and not kept[0] and re.search(r"\d", plain)
                  and not any(re.search(pat, plain) for pat, _ in BANNED) and not VAGUE_COMPARE.search(plain))
            if ok:
                kept[0] = True
                return f"<strong>{inner}</strong>"
            unwrapped += 1
            return inner
        out.append(_STRONG.sub(fix, part))
    if unwrapped:
        fixes.append(f"강조 규칙에 맞지 않는 굵게 {unwrapped}곳을 풂(섹션당 1개·숫자 든 사실 문장만)")
    return "".join(out)


def _drop_repeated_faq(h, fixes):
    """11-11(백로그 6-8): FAQ 답이 본문 숫자만 다시 읽는 문답이면 뺀다. 11-10 에너지·VOO·인구사회 사람 읽기 셋 모두 'FAQ가 본문 되풀이',
    기획 지시('본문에서 다루지 않은 각도')만으로는 안 고쳐짐. 답의 숫자가 2개 이상이고 모두 FAQ 앞 본문에 이미 있으면 되풀이로 본다.
    빼서 본문이 MIN_CHARS+100자보다 짧아지면 멈춘다(11-10 환율 글이 2,497자로 '너무 얇음'에 걸림). 다 빠지면 FAQ 소제목도 뺀다."""
    m = re.search(r"<h3[^>]*>[^<]*자주 묻는[^<]*</h3>", h)
    if not m:
        return h
    nxt = re.search(r"<h[1-3]\b", h[m.end():])
    end = m.end() + nxt.start() if nxt else len(h)
    body_nums = _num_set(text_of(h[:m.start()]))
    block = h[m.end():end]
    items = re.findall(r"<h4[^>]*>.*?</h4>.*?(?=<h4\b|$)", block, flags=re.S)
    if not items:
        return h
    keep, dropped = [], []
    total = len(text_of(re.sub(r"<h1[^>]*>.*?</h1>", "", h, flags=re.S)))
    for it in items:
        ans = text_of(re.sub(r"<h4[^>]*>.*?</h4>", "", it, flags=re.S))
        nums = _num_set(ans)
        if len(nums) >= 2 and nums <= body_nums and total - len(text_of(it)) >= MIN_CHARS + 100:
            total -= len(text_of(it))
            dropped.append(text_of(re.search(r"<h4[^>]*>(.*?)</h4>", it, flags=re.S).group(1))[:30])
        else:
            keep.append(it)
    if not dropped:
        return h
    fixes.append(f"본문 숫자만 되풀이한 FAQ {len(dropped)}개 삭제: {'; '.join(dropped)}")
    new_block = "".join(keep)
    return (h[:m.end()] + new_block + h[end:]) if keep else (h[:m.start()] + h[end:])


def fix_and_check(html):
    fixes, issues = [], []
    h = html or ""

    new = re.sub(r"```[a-zA-Z]*\n?|```", "", h)
    if new != h:
        fixes.append("코드 울타리(```) 제거")
        h = new
    # 국내 종목 코드 뒤의 '.KS'(야후 표기)는 독자에게 뜻 없는 기술 표기(11-08 사람 눈 읽기: '360750.KS는 가격 변화…') → 지운다
    new = re.sub(r"(?<![\w/=.])(\d{6})\.KS(?![A-Za-z0-9])", r"\1", h)
    if new != h:
        fixes.append("종목 코드의 .KS 표기 제거")
        h = new
    # 12-11 1325: 용어 풀이가 같은 말 뒤에 또 붙어 '0.1%p(%p(퍼센트포인트): …)' → '0.1%p(퍼센트포인트: …)'
    new = re.sub(r"%p\(%p\(퍼센트포인트\)\s*:?\s*", "%p(퍼센트포인트: ", h)
    if new != h:
        fixes.append("겹친 용어 풀이 괄호 정리")
        h = new
    # 12-10 1316: 종목 코드(숫자 6자리) 뒤 조사를 받침 없는 글자로 씀('479080가·는·와') → 끝 숫자 읽기로 맞춤
    # 받침 있음: 0(영)·1(일)·3(삼)·6(육)·7(칠)·8(팔) / 없음: 2(이)·4(사)·5(오)·9(구)
    pairs = {"이": "가", "은": "는", "을": "를", "과": "와"}
    def _josa(m):
        code, j = m.group(1), m.group(2)
        hard = code[-1] in "013678"
        for a, b in pairs.items():
            if j in (a, b):
                return code + (a if hard else b)
        return m.group(0)
    new = re.sub(r"(?<![\d.,])(\d{6})(이|가|은|는|을|를|과|와)(?=[\s,.·)])", _josa, h)
    if new != h:
        fixes.append("종목 코드 뒤 조사 맞춤")
        h = new
    new = re.sub(r"(<h[1-4][^>]*>\s*(?:🔸\s*)?)part\s*\d+\s*[:.\-)]?\s*", r"\1", h, flags=re.I)
    if new != h:
        fixes.append("제목의 Part 번호 제거")
        h = new
    new = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", h)
    new = re.sub(r"(?m)^\s*#{2,4}\s+(.+)$", r"<h3>\1</h3>", new)
    if new != h:
        fixes.append("마크다운 표기를 HTML로 변환")
        h = new
    # 11-19 보수 가이드: 고쳐쓰기 때마다 계좌 문장이 '…ETF를 선택해야 하며'→'…ETF를 활용해야 합니다'로 모양만 바뀌어 다시 걸림(금지 표현)
    # → 판 2개를 버림. 'ETF를 ~해야'만 코드가 사실 꼴('~하는 방법이 있습니다')로 바꾼다. '3년 가입해야' 같은 제도 조건은 건드리지 않음(가입 뺌).
    ends = {"합니다": "있습니다", "한다": "있다", "해요": "있어요", "하며": "있으며", "하고": "있고", "하므로": "있으므로"}
    new = re.sub(r"(ETF를|ETF로)\s*(선택|활용|매수|구매)해야\s*(합니다|한다|해요|하며|하고|하므로)",
                 lambda m: f"ETF를 {m.group(2)}하는 방법이 {ends[m.group(3)]}", h)
    if new != h:
        fixes.append("'ETF를 ~해야' 권유 꼴을 '~하는 방법이 있다'로")
        h = new
    # 링크 뒤 조사 띄어쓰기('세무사신문 의 보도') 붙이기
    new = re.sub(r"</a>\s+(의|은|는|이|가|을|를|에서|에|와|과|도|의\s)(?=[\s,.])", r"</a>\1", h)
    if new != h:
        fixes.append("링크 뒤 조사 띄어쓰기 붙임")
        h = new
    # 마크다운 목록("* 항목", "- 항목" 줄)이 그대로 남으면 화면에 별표가 보인다(2026-11-05 VOO 정리) → HTML 목록으로
    def _md_list(m):
        items = [re.sub(r"^\s*[\*\-•]\s+", "", ln) for ln in m.group(0).strip().splitlines() if ln.strip()]
        return "\n<ul>" + "".join(f"<li>{it}</li>" for it in items) + "</ul>\n"
    new = re.sub(r"(?m)(?:^[ \t]*[\*\-•][ \t]+(?!\*)\S.*(?:\n|$)){2,}", _md_list, h)
    if new != h:
        fixes.append("마크다운 목록을 HTML 목록으로 변환")
        h = new
    new = re.sub(r"<img[^>]*>", "", h)
    if new != h:
        fixes.append("AI가 넣은 <img> 제거(그림은 시스템이 넣음)")
        h = new
    # 한국어 용어 뒤 괄호 속 소문자 영어 원어('인증 해제 공격(de-authentication attack)')는 지운다(11-12 신기술: 0.94 글이 이 'attack'
    # 하나로 고쳐쓰기 3판 내내 막힘). 한국어 이름이 이미 있어 뜻은 그대로. 대문자로 시작하는 고유명사('비살 샤르마(Vishal Sharma)')는 둔다.
    # 약 일반명(brelovitug 등)·블로그 이름은 독자가 찾아볼 이름이라 둔다(english_words와 같은 예외 - 지난 초안 21곳 돌려 보고 정함)
    new = re.sub(r"(?<=[가-힣])\s?\(((?:[a-z][a-z-]*)(?:\s+[a-z][a-z-]*)*)\)",
                 lambda m: m.group(0) if (m.group(1) in ENGLISH_OK or DRUG_NAME.search(m.group(1))) else "", h)
    if new != h:
        fixes.append("한국어 용어 뒤 괄호 속 영어 원어 지움")
        h = new

    # <p> 없이 맨 글자로 쓴 줄은 문단으로 감싼다(2026-11-06: 정리 부분이 맨 글자라 반복 문장 자동 삭제가 못 잡음)
    new = _wrap_bare_lines(h)
    if new != h:
        fixes.append("맨 글자 줄을 문단(<p>)으로 감쌈")
        h = new

    # 똑같은 문단(<p>)이 두 번 나오면 뒤엣것 삭제
    seen = set()

    def _dedupe(m):
        key = text_of(m.group(0))
        if len(key) >= 25 and key in seen:
            fixes.append(f"중복 문단 삭제: {key[:30]}…")
            return ""
        seen.add(key)
        return m.group(0)
    h = re.sub(r"<p[^>]*>.*?</p>", _dedupe, h, flags=re.S)
    h = _drop_repeated_sentences(h, fixes)
    h = _drop_repeated_faq(h, fixes)
    h = _keep_section_answers(h, fixes)

    # 한 줄 정리(2026-11-08 사용자 제안): 표기를 하나로 맞추고, 반복 검사에서는 뺀다(정리 내용을 한 줄로 다시 짚는 게 원래 역할)
    new = ONE_LINE.sub(lambda m: f"<p><strong>{ONE_LINE_LABEL}:</strong> {m.group(1).strip()}</p>", h)
    if new != h:
        if [text_of(x) for x in re.findall(r"<p[^>]*>.*?</p>", new, flags=re.S)] != \
                [text_of(x) for x in re.findall(r"<p[^>]*>.*?</p>", h, flags=re.S)]:
            fixes.append("한 줄 정리 표기 통일")
        h = new
    one = ONE_LINE.search(h)
    text = text_of(h)
    if re.search(r"(?<![A-Za-z])N/A(?![A-Za-z])|해당 없음으로 (기재|표시)", text):
        issues.append("N/A 언급: 자료에 값이 없는 항목은 아예 쓰지 말 것")
    for pat, why in BANNED:
        for m in re.finditer(pat, text):
            # 따옴표 안에 있으면 기사·자료 표현을 인용한 것이라 허용(예: '사상 최대'라고 보도)
            before, after = text[max(0, m.start() - 25):m.start()], text[m.end():m.end() + 25]
            quoted = re.search(r"['‘“\"][^'’”\"]*$", before) and re.match(r"^[^'‘“\"]*['’”\"]", after)
            if not quoted:
                issues.append(f"금지 표현 '{m.group(0)}': {why}")
                break
    # 답이 '자료에 없다'뿐인 FAQ(11-08 사람 눈 읽기: 인구사회 글 FAQ 3개 중 2개가 "자료에 명시되어 있지 않습니다"로 끝남 - 독자에게 쓸모 없음)
    faq = re.search(r"자주 묻는 질문(.*?)(<h[23][^>]*>[^<]*(정리|마무리)|$)", h, flags=re.S)
    if faq:
        empty = [q for q in re.findall(r"<p[^>]*>(.*?)</p>", faq.group(1), flags=re.S)
                 if re.search(r"(명시되어|포함되어|나와|담겨) 있지 않|자료에(는)? (없|포함되지 않)|확인할 수 없", text_of(q))]
        if empty:
            issues.append(f"답이 없는 FAQ {len(empty)}개 - 답이 '자료에 없다'뿐인 질문은 빼고, 자료로 답할 수 있는 질문만 남길 것")
    puff = [w for w in PUFFERY if w in text]
    if puff:
        issues.append(f"{SOFT}꾸밈말 {', '.join(puff[:4])} - 숫자나 사실로 바꿀 수 있으면 바꿀 것")
    broken = re.search(r"[가-힣][a-z]{3,}", re.sub(r"https?://\S+", " ", text))
    if broken:
        issues.append(f"깨진 단어 '{broken.group(0)}': 한글과 영어가 한 단어에 섞임 - 올바른 한국어 단어로 고칠 것")
    # 연도별 숫자 줄글 나열(2026-11-03 사회 글 "2017년 7,356,106명, 2018년 7,650,408명, …"): 흐름은 그래프가 보여준다
    for para in re.findall(r"<p[^>]*>(.*?)</p>", h, flags=re.S):
        pt = text_of(para)
        # '2022년 1월 3일' 같은 날짜는 나열이 아니다(2026-11-07 비교 글: 날짜를 연도별 숫자로 잘못 세어 1.0점 판이 떨어짐)
        years = re.findall(r"(?:19|20)\d{2}년\s*(?:에는?\s*)?[-+]?\d[\d,.]*(?![\d,.]|\s*월)", pt)
        # 날짜별 나열도 같은 문제(2026-11-05 에너지 글 "10월 2일 424,134천 배럴, 10월 9일 415,577천 배럴, …")
        days = re.findall(r"\d{1,2}월\s*\d{1,2}일(?:\s*기준)?(?:에는?|은|는)?\s*[-+]?\d[\d,.]*", pt)
        if len(years) >= 5 or len(days) >= 4:
            many = years if len(years) >= 5 else days
            issues.append(f"{'연도' if many is years else '날짜'}별 숫자 줄글 나열({len(many)}개, 예: '{many[0]}…') - 흐름은 그래프가 "
                          "보여주니 시작·전환점·최근 값만 쓰고 그 뜻을 설명할 것")
            break
    # 12-08 870: 분기·기간 숫자를 <li>로 3줄 이상 나열(C7 - 854·870 2편 연속, 작가 지시만으로 안 됨) → 고쳐쓰기 대상
    for ul in re.findall(r"<[uo]l[^>]*>(.*?)</[uo]l>", h, flags=re.S):
        items = [text_of(li).strip() for li in re.findall(r"<li[^>]*>(.*?)</li>", ul, flags=re.S)]
        per = [t for t in items if PERIOD_LI.match(t) and re.search(r"\d", t[6:])]
        if len(per) >= 3:
            issues.append(f"분기·기간 숫자 목록({len(per)}줄, 예: '{per[0][:40]}…') - 목록을 지우고 C7대로: 분기는 연간 흐름과 같은 방향인지 한 가지, "
                          "기간 수익률은 비교 대상보다 앞섰는지와 차이가 가장 큰(또는 작은) 기간 하나만 문장으로")
            break
    vague = vague_comparisons(h)
    if vague:
        # 참고만(막지 않음): 지난 기록에서 정책 지적 판 11개 중 8개를 잡았지만, 통과한 좋은 글 4편에서도 걸림
        # ('이익에 따라 유리한 계좌가 달라집니다'처럼 중립 설명) → 막으면 좋은 글을 해침
        issues.append(f"{SOFT}숫자 없는 판단 비교 {len(vague)}곳('{vague[0]}…') - '유리하다·훨씬' 대신 두 숫자를 나란히 쓸 것"
                      "(예: '거치식 -32.6%, 적립식 -14.9%로 적립식의 하락 폭이 작았다')")
    m = DIRECT_VS_ETF.search(text_of(h))
    if m:
        # 12-02 832: '직접 투자와 ETF 중 어느 방식이 맞는지 고려'(C11·G) 2번째(11-25도 같은 꼴) - 검토가 못 잡아 코드로
        issues.append(f"{SOFT}직접 투자 vs ETF 고르기 문장('{m.group(0)[:60]}…') - 어느 쪽이 맞는지 권하거나 고르라고 하지 말고, "
                      "비중 숫자로 '얼마가 들어가는지'만 보여 줄 것(C11)")
    eng = english_phrases(h)
    if eng:
        issues.append(f"영어 문구 '{eng[0]}' - 한국어 글이므로 한국어로 바꿀 것(종목 코드·고유명사는 괜찮음)")
    else:
        word = english_words(h)
        if word:
            issues.append(f"영어 단어 '{word[0]}' - 한국어 문장 속 영어 단어는 한국어로 바꿀 것(예: excess → 초과, absolute → 절대적)")
    awk = [why for w, why in AWKWARD.items() if w in text]
    if awk:
        issues.append(f"{SOFT}어려운 말: {'; '.join(awk[:3])}")
    for v in VAGUE_SOURCES:
        if v in text:
            issues.append(f"확인할 수 없는 출처 표현: '{v}' - 링크 있는 기사로 바꾸거나 삭제")
    # 11-24(L11): 정리의 '첫째·둘째·셋째' 틀이 공개·예약 12편 모두 같았음(외부 검토) - 규칙만으론 남아서 코드로
    from ondo.checks.crosspost import summary_pattern, time_words
    if summary_pattern(0, h):
        issues.append("정리 섹션의 '첫째·둘째·셋째' 목록 - 모든 글이 같은 꼴이 됨. 이 글만의 '그래서 무엇이 달라지나' 1~2문장으로 쓸 것")
    for _k, _ids, what in time_words(0, h)[:1]:   # 11-24: '국회 심의 중'처럼 시점을 타는 말은 금방 틀린 글이 됨
        issues.append(f"{SOFT}시점을 타는 말('…{what.strip()[:40]}…') - 자료에 날짜와 근거가 없으면 빼고, 있으면 '○년 ○월 기준'을 붙일 것")
    n_tables = len(re.findall(r"<table", h, flags=re.I))
    if n_tables > 1:
        issues.append(f"표가 {n_tables}개: 표는 1개만, 나머지는 문장으로")
    body_chars = len(text_of(re.sub(r"<h1[^>]*>.*?</h1>", "", h, flags=re.S)))
    if body_chars < HARD_MIN_CHARS:
        issues.append(f"너무 얇음: 본문 {body_chars}자 - 같은 말을 늘리지 말고, 자료에 있는데 안 쓴 사실로 설명을 보탤 것")
    elif body_chars < MIN_CHARS:
        issues.append(f"{SOFT}조금 얇음: 본문 {body_chars}자 - 같은 말을 늘리지 말고, 자료에 있는데 안 쓴 사실이 있으면 보탤 것")
    if not re.search(r"<h1[^>]*>.*?</h1>", h, flags=re.S):
        issues.append("제목(<h1>) 없음")
    if not re.search(r"태그:\s*\S", h):
        issues.append("마지막 태그 줄(태그: ...) 없음")
    if not one:
        issues.append(f"한 줄 정리 없음 - 정리 섹션 마지막 문단으로 '<p><strong>{ONE_LINE_LABEL}:</strong> …</p>' 한 문장"
                      "(40~80자, 글 전체에서 기억할 핵심 하나)을 넣을 것")
    else:
        body = text_of(one.group(1))
        after = h[:one.start()].rfind("<h3")
        if len(re.findall(r"\d[\d,.]*%?", body)) >= 3:
            issues.append(f"{SOFT}한 줄 정리에 숫자가 많음 - 숫자는 많아야 1개, 기억할 핵심 하나만 남길 것")
        if len(body) > 100:
            issues.append(f"{SOFT}한 줄 정리가 {len(body)}자 - 80자 안팎의 한 문장으로 줄일 것")
        if after < 0 or "정리" not in text_of(h[after:h.find("</h3>", after) + 5]):
            issues.append(f"{SOFT}한 줄 정리가 '정리' 섹션 밖에 있음 - 정리 섹션 마지막 문단으로 옮길 것")
    text_rep = text_of(ONE_LINE.sub("", h))        # 반복 검사용(한 줄 정리 제외)
    dup = [s for s in _sentences(text_rep) if text_rep.count(s) > 1]
    if dup:
        issues.append(f"같은 문장 반복: '{dup[0][:30]}…'")
    pairs = similar_sentences(text_rep)
    if pairs:
        tag = "" if len(pairs) >= 2 else SOFT
        issues.append(f"{tag}비슷한 문장 반복 {len(pairs)}쌍 - 한 번만 남기고 지울 것. 예: '{pairs[0][0][:40]}…' / '{pairs[0][1][:40]}…'")
    for head, where, sent in repeat_sentences(h)[:3]:     # 11-22 백로그 105: 앞에서 쓴 숫자만 다시 늘어놓는 문장(요약 습관)
        issues.append(f"{SOFT}{where} 숫자 되풀이: '{sent[:60]}…'({head[:20]}) - 새 정보 없이 앞의 숫자만 다시 씀: 지우거나 숫자 없이 뜻만 남길 것")
    # 같은 숫자가 서로 다른 사실일 수 있다(2,000만 원 = ISA 납입 한도이자 금융소득종합과세 기준) → 참고만
    for raw, n in repeated_numbers(text):
        issues.append(f"{SOFT}같은 숫자 '{raw}'를 {n}번 씀 - 같은 사실을 되풀이한 것이면 줄일 것(다른 사실이면 그대로 둠)")
    # 12-04 연도 나열(R20) 2번(846·857 3차 - 통과 글, 검토가 못 잡음): 한 문단에 '20NN년 … +N%/-N%'(부호 있는 수익률)가 서로 다른 해 3개 이상이면 고쳐쓰기로
    for para in re.split(r"</?(?:p|h[1-6]|div|ul|ol|li|table|tr|td|th)\b[^>]*>", h):   # 857: 굵은 문장이 <p> 밖에 있었음 → 블록 경계로 나눔
        yrs = set(re.findall(r"(20\d\d)년[^.%<]{0,25}?[+\-−]\d+(?:\.\d+)?%", para))
        if len(yrs) >= 3:
            issues.append(f"연도별 수익률 나열({len(yrs)}개 해, '{text_of(para)[:40]}…') - 연도별 숫자는 시스템 표에 있음: "
                          "가장 좋았던 해·나빴던 해(또는 두 상품이 갈린 해)만 문장으로 남길 것")
            break
    else:   # 12-04 884: 2021(굵은 문장)·2022+2023·2024+2025로 블록을 나눠 빠져나감 → 한 섹션 안 서로 다른 해 4개 이상도
        for sec in re.split(r"<h3\b", h)[1:]:
            yrs = set(re.findall(r"(20\d\d)년[^.%<]{0,25}?[+\-−]\d+(?:\.\d+)?%", re.sub(r"<table[\s\S]*?</table>", "", sec)))
            if len(yrs) >= 4:
                issues.append(f"연도별 수익률 나열(한 섹션에 {len(yrs)}개 해, '{text_of('<h3' + sec)[:30]}…') - 문단을 나눠도 나열임: "
                              "가장 좋았던 해·나빴던 해(또는 두 상품이 갈린 해)만 문장으로 남길 것")
                break
    cells = [c for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", h, flags=re.S) if text_of(c) in EMPTY_CELLS]
    if cells:
        issues.append(f"표에 빈칸 표시('{text_of(cells[0])}') {len(cells)}곳 - 값이 없는 줄·칸은 표에서 빼거나 표 구성을 바꿀 것")
    return h, issues, fixes


ENGLISH_OK = {"ondo"}     # 블로그 이름


# 약의 국제 일반명(INN) 어미 - 고유명사라 한국어로 바꿀 말이 없다(2026-11-09 바이오: elebsiran·brelovitug가 '영어 단어'로 막혀 작가가 피할 길이 없었음)
DRUG_NAME = re.compile(r"(?:siran|mab|tug|bart|mig|ment|nib|parib|ciclib|lisib|tinib|cept|glutide|gliflozin|tide|previr|asvir|buvir|vudine|"
                       r"sartan|pril|olol|stat|mycin|cillin|cycline|azole|platin|taxel|rubicin|gene|cel|leucel|ersen)$")


def english_words(html):
    """한국어 문장 속 소문자 영어 단어(3글자 이상, 11-10까지는 4글자). 11-08: 'excess 금액', 'absolute한' 같은 단어가 검토에선 '사소'라 통과를 못 막음.
    지난 임시글 148개에 돌려 보니 'ondo'(블로그 이름) 말고는 모두 진짜 실수였다(fluctuations·distortion·intermediate 등).
    종목 코드는 대문자라 안 걸림. 링크 주소·태그 줄은 뺀다."""
    t = re.sub(r"태그:.*", " ", text_of(re.sub(r"<a\b[^>]*>", "", html)))
    t = re.sub(r"https?://\S+|\S+@\S+", " ", t)
    out = []
    # 11-10: 3글자로 넓힘 - VOO 글 'low 보수'가 통과(지난 초안 전부에 돌려 보니 3글자는 'low' 1번과 '&amp;'의 amp뿐 → &는 앞에서 뺌)
    for m in re.finditer(r"(?<![A-Za-z./@#&-])([a-z]{3,})(?![A-Za-z./@;-])", t):
        w = m.group(1)
        if w not in ENGLISH_OK and not DRUG_NAME.search(w) and re.search(r"[가-힣]", t[max(0, m.start() - 12):m.end() + 8]):
            out.append(w)
    return out


def english_phrases(html):
    """본문에 소문자 영어 단어가 3개 이상 이어진 구절(예: 'calculated by ondo'). 링크 주소·태그 줄·코드는 뺀다."""
    t = re.sub(r"태그:.*", " ", text_of(html))
    t = re.sub(r"https?://\S+|\S+@\S+", " ", t)
    return re.findall(r"(?<![A-Za-z&])[a-z]{2,}(?:\s+[a-z]{2,}){2,}(?![A-Za-z])", t)


_CONTAINERS = ("p", "li", "td", "th", "table", "ul", "ol", "blockquote", "figure", "div", "script", "style", "h1", "h2",
               "h3", "h4", "a", "strong", "span")


def _wrap_bare_lines(h):
    out, depth = [], 0
    for line in (h or "").split("\n"):
        st = line.strip()
        if depth == 0 and st and not st.startswith("<") and not st.startswith("태그:") and re.search(r"[가-힣]", st):
            line = f"<p>{st}</p>"
        else:
            opens = len(re.findall(r"<(%s)(\s[^>]*)?>" % "|".join(_CONTAINERS), line, flags=re.I))
            closes = len(re.findall(r"</(%s)>" % "|".join(_CONTAINERS), line, flags=re.I))
            depth = max(0, depth + opens - closes)
        out.append(line)
    return "\n".join(out)


def link_sources(h, facts_text, fixes=None):
    """본문에 링크 없이 쓴 매체명에 자료의 기사 주소로 링크를 건다(첫 번째 한 곳만).
    2026-11-07 VOO: 'TradingKey 보도에서도', '자본시장뉴스에서도'처럼 링크 없이 인용 → 사실 검증이 '중요'로 두 번 지적해 떨어짐.
    자료의 뉴스 줄 모양: '- 제목 - 매체 (매체) https://...'. 이미 링크가 걸린 매체는 건드리지 않는다."""
    pairs = re.findall(r"\(([^()\n]{2,30})\)\s+(https?://\S+)", facts_text or "")
    for name, url in pairs:
        name = name.strip()
        if re.search(r"<a\b[^>]*>[^<]*" + re.escape(name), h):
            continue
        # 태그 밖 글자 속 첫 번째 매체명만(태그 속성·다른 링크 안은 건너뜀)
        parts = re.split(r"(<a\b.*?</a>|<[^>]+>)", h, flags=re.S)
        for i, part in enumerate(parts):
            if part.startswith("<") or name not in part:
                continue
            parts[i] = part.replace(name, f'<a href="{url}" target="_blank" rel="noopener">{name}</a>', 1)
            h = "".join(parts)
            if fixes is not None:
                fixes.append(f"매체명 링크 추가: {name}")
            break
    return h


def news_number_claims(h, facts_text):
    """뉴스 링크가 든 문장에 그 기사 제목에 없는 숫자가 있으면 지적(12-12, 2번째 - 1325 '시장 보도 내용처럼'+계산 숫자,
    1363 한국경제 기사를 미국 VIX 통계 문장에 붙임). 기사는 제목만 받으므로 제목에 없는 숫자를 그 기사 출처로 쓰면 오인용이다.
    자료의 뉴스 줄 모양: '- 제목 - 매체 (매체) https://...'."""
    titles = {}
    for line in (facts_text or "").splitlines():
        m = re.match(r"\s*-\s*(.+?)\s+\([^()\n]{2,30}\)\s+(https?://\S+)", line)
        if m:
            titles[m.group(2)] = m.group(1)
    if not titles:
        return []
    out = []
    for block in re.findall(r"<(?:p|li)\b[^>]*>.*?</(?:p|li)>", h or "", flags=re.S):
        for url, anchor in re.findall(r'<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>', block, flags=re.S):
            title = titles.get(url)
            if title is None:
                continue
            anchor = text_of(anchor).strip()
            sent = next((x for x in _sentences(text_of(block)) if anchor and anchor in x), "")
            bad = [n for n in re.findall(r"[-+]?\d[\d,]*(?:\.\d+)?", sent) if n.lstrip("+-") not in title]
            if bad:
                out.append(f"뉴스 링크 문장에 기사 제목에 없는 숫자 {', '.join(bad[:3])}('{sent[:50]}…') - 기사는 제목만 받았으므로 "
                           f"자료 숫자는 링크 없는 문장으로 나누고, 링크 문장에는 제목에 있는 사실만 쓸 것")
    return out


TAX_PAGE = "https://ondo99.com/tax-account-numbers/"


def link_account_page(h, fixes=None):
    """12-09 회의(IDEAS 14): 계좌(ISA·연금저축·IRP) 문장 끝에 세금·계좌 숫자 페이지 링크를 한 번 붙인다.
    독자 가치 검토의 개선 제안 12개 중 5개가 '계좌별 가능 여부·기준' - 글마다 설명을 늘리지 않고 법령 원문으로 확인한 한 곳으로.
    이미 그 페이지 링크가 있거나, 한국어 글이 아니거나, 계좌 문장이 없으면 그대로."""
    if TAX_PAGE.rstrip("/") in h or not re.search(r"[가-힣]", h):
        return h
    parts = re.split(r"(<a\b.*?</a>|<[^>]+>)", h, flags=re.S)
    in_p = False
    for i, part in enumerate(parts):
        if part.startswith("<"):
            tag = part[1:3].lower()
            if re.match(r"<p[\s>]", part, re.I):
                in_p = True
            elif part.lower().startswith("</p"):
                in_p = False
            continue
        if not in_p:
            continue
        m = re.search(r"(ISA|연금저축|IRP)[^.!?]*?(니다)\.", part)
        if not m:
            continue
        end = m.end() - 1                      # 마침표 앞
        link = f'(계좌별 한도와 날짜: <a href="{TAX_PAGE}">세금·계좌 숫자와 날짜</a>)'
        parts[i] = part[:end] + link + part[end:]
        if fixes is not None:
            fixes.append("계좌 문장에 세금·계좌 페이지 링크")
        return "".join(parts)
    return h


def _drop_repeated_sentences(h, fixes):
    """글자까지 똑같은 문장이 여러 문단에 있으면 하나만 남긴다(2026-10-31: 도입 문장이 FAQ에 그대로 반복돼
    고쳐쓰기 2번으로도 안 없어짐). 지우면 문단이 거의 빈칸이 되는 자리(예: FAQ 답)는 남기고 다른 쪽을 지운다."""
    blocks = list(re.finditer(r"<(p|li)[^>]*>.*?</\1>", h, flags=re.S))
    texts = [text_of(b.group(0)) for b in blocks]
    seen = {}
    for i, t in enumerate(texts):
        for s in _sentences(t):
            seen.setdefault(s, []).append(i)
    remove = {}                                   # 문단 번호 → 지울 문장들
    for s, where in seen.items():
        where = sorted(set(where))
        if len(where) < 2:
            continue
        left = {i: len(texts[i].replace(s, "").strip()) for i in where}
        keep = min(where, key=lambda i: (left[i], i))          # 그 문장이 가장 꼭 필요한 문단에 남긴다
        for i in where:
            if i != keep and left[i] >= 20:
                remove.setdefault(i, []).append(s)
    if not remove:
        return h
    out, last = [], 0
    for i, b in enumerate(blocks):
        out.append(h[last:b.start()])
        seg = b.group(0)
        for s in remove.get(i, []):
            if s in seg:
                seg = seg.replace(s, "", 1)
                fixes.append(f"반복 문장 삭제: {s[:30]}…")
        out.append(seg)
        last = b.end()
    out.append(h[last:])
    return "".join(out)


def _nums(t):
    return set(re.findall(r"\d[\d,]*\.?\d*", t or ""))


def drop_copied_tables(h, visual_texts, fixes):
    """작가가 시각 자료(코드가 넣는 표·그래프)의 숫자를 베껴 표를 또 만들면 그 표를 지운다(2026-10-31 VOO: 비용 비교표를
    손으로 다시 만들어 칸이 뒤섞임). 표의 숫자 중 절반 이상, 3개 이상이 시각 자료 숫자와 같으면 베낀 표로 본다."""
    pool = set()
    for t in visual_texts or []:
        pool |= {n for n in _nums(t) if len(n.replace(",", "").replace(".", "")) >= 3}
    if not pool:
        return h

    def _check(m):
        ns = {n for n in _nums(text_of(m.group(0))) if len(n.replace(",", "").replace(".", "")) >= 3}
        same = ns & pool
        if len(same) >= 3 and len(same) >= len(ns) / 2:
            fixes.append(f"시각 자료를 베낀 표 삭제(같은 숫자 {len(same)}개)")
            return ""
        return m.group(0)
    return re.sub(r"<table.*?</table>", _check, h, flags=re.S | re.I)



def table_rereads(h, visual_texts, min_same=3):
    """12-01: 계산표(코드가 넣는 표)의 숫자를 문장 하나에 3개 이상 다시 읽으면 [참고] 지적 → 고쳐쓰기에 전달(R9).
    854(ETF별 100만 원 중 몫)·870(실적표 4년 매출·영업이익 줄글)에서 2번 - 지부 IMPROVE. 연도(19xx·20xx)는 세지 않음."""
    def nums(t):
        return {n for n in _nums(t) if len(n.replace(",", "").replace(".", "")) >= 2 and not re.fullmatch(r"(19|20)\d\d", n)}
    pool = set()
    for t in visual_texts or []:
        pool |= nums(t)
    if not pool:
        return []
    out = []
    body = re.sub(r"<table.*?</table>|<div class=\"ondo-calc\".*?</div>", " ", h or "", flags=re.S | re.I)
    for blk in re.findall(r"<p[^>]*>.*?</p>|<[uo]l[^>]*>.*?</[uo]l>", body, flags=re.S):
        txt = text_of(blk)
        if blk.startswith(("<ul", "<ol")):
            # 12-02 T17: 표 칸을 목록으로 옮기면 문장 검사를 빠져나감(1129 기간별 표 12칸 중 6칸 <li>, 지부 IMPROVE 12-01)
            same = nums(txt) & pool
            if len(same) >= 4:
                out.append(f"{SOFT}계산표 숫자를 목록으로 다시 읽음(R9 - 표가 이미 보여 줌, 핵심 하나만): '{txt[:80]}'")
            continue
        hit = False
        for sent in _sentences(txt):
            same = nums(sent) & pool
            if len(same) >= min_same:
                out.append(f"{SOFT}계산표 숫자를 문장으로 다시 읽음(R9 - 표가 이미 보여 줌, 전환점·뜻 하나만): '{sent[:80]}'")
                hit = True
        if not hit:
            # 12-02 T17: 문장마다 2개씩 나눠 읽기(1129 'QQQ 달러 +7.1%·원화 -3.0% / GLD -14.8%·-22.9%') - 문단 숫자 대부분이 표 숫자
            n = nums(txt)
            same = n & pool
            if len(same) >= 4 and len(same) / len(n) >= 0.8:
                out.append(f"{SOFT}계산표 숫자를 문장마다 나눠 다시 읽음(R9 - 표가 이미 보여 줌, 전환점·뜻 하나만): '{txt[:80]}'")
    return out[:3]

def drop_list_rereads(h, visual_texts, fixes=None):
    """12-03 832 3차: 표 숫자를 <li>로 다시 읽은 목록이 [참고]라 통과본에 3개 남음(R9 재발 8) → 코드가 그 목록을 지움
    (표가 이미 보여 줌 - Gemini 안 씀). 바로 앞의 '다음과 같습니다' 안내 문장도 같이 지움. 문장 되읽기는 지우지 않음(뜻이 섞임)."""
    pool = set()
    for t in visual_texts or []:
        pool |= {n for n in _nums(t) if len(n.replace(",", "").replace(".", "")) >= 2 and not re.fullmatch(r"(19|20)\d\d", n)}
    if not pool:
        return h

    def _drop(m):
        txt = text_of(m.group("ul"))
        same = {n for n in _nums(txt) if not re.fullmatch(r"(19|20)\d\d", n)} & pool
        if len(same) >= 4:
            if fixes is not None:
                fixes.append(f"계산표 숫자를 다시 읽은 목록 삭제(R9): '{txt[:40]}'")
            return ""
        return m.group(0)
    return re.sub(r"(?:[^.<>]*(?:다음과|아래와) 같습니다[.:]?\s*)?(?P<ul><([uo])l[^>]*>.*?</\2l>)", _drop, h or "", flags=re.S)


ONE_LINE_LABEL = "한 줄 정리"
ONE_LINE = re.compile(r"<p[^>]*>\s*(?:<(?:strong|b)>\s*)?(?:📌\s*)?한\s?줄\s?(?:정리|요약|평)\s*[:：]?\s*(?:</(?:strong|b)>)?"
                      r"\s*[:：]?\s*(.+?)</p>", re.S)
DIRECT_VS_ETF = re.compile(r"(직접|단일 종목|개별 종목)[^.!?]{0,30}(ETF|간접)[^.!?]{0,40}(맞는지|맞는 방식|고려해|선택하|적합)")
PERIOD_LI = re.compile(r"(?:(?:19|20)\d{2}년\s*)?(?:\d{1,2}\s*[~-]\s*\d{1,2}월|[1-4]\s*분기|Q[1-4])|(?:최근\s*)?\d{1,2}\s*(?:개월|년)\s*[:：]")
SOFT = "[참고] "     # 이 표시가 붙은 지적은 고쳐쓰기에 전달만 하고 발행을 막지는 않는다


def blocking(issues):
    return [i for i in issues if not i.startswith(SOFT)]


EMPTY_CELLS = {"확인 필요", "제공 안 됨", "정보 없음", "N/A", "-", "–", "없음(자료 없음)", "자료 없음", "미제공"}


def _grams(s, n=3):
    s = re.sub(r"\s+", "", s)
    return {s[i:i + n] for i in range(max(0, len(s) - n + 1))}


def similar_sentences(text, threshold=0.55, limit=5):
    """뜻이 거의 같은 문장 쌍(글자 3개 묶음이 55% 이상 겹침). 반복으로 분량을 채운 흔적을 잡는다."""
    sents = _sentences(text)
    grams = [_grams(s) for s in sents]
    out = []
    for i in range(len(sents)):
        for j in range(i + 1, len(sents)):
            a, b = grams[i], grams[j]
            if a and b and len(a & b) / len(a | b) >= threshold:
                out.append((sents[i], sents[j]))
                if len(out) >= limit:
                    return out
    return out


def repeated_numbers(text, max_times=3):
    """단위가 붙은 같은 숫자(예: 22%, 250만 원)가 max_times번 넘게 나오면 [(숫자, 횟수)]."""
    from collections import Counter
    found = re.findall(r"\d[\d,]*(?:\.\d+)?\s*(?:%p|%|만\s?원|억\s?원|원|달러)", text)
    counts = Counter(re.sub(r"\s+", "", f) for f in found)
    return [(k, v) for k, v in counts.most_common() if v > max_times][:3]


_REP_NUM = re.compile(r"-?\d[\d,]*(?:\.\d+)?")


def _rep_tokens(t):
    out = set()
    for x in _REP_NUM.findall(t):
        v = x.replace(",", "")
        if re.fullmatch(r"(19|20)\d\d", v) or len(v.strip("-")) < 2:     # 연도·한 자리 숫자는 겹쳐도 되풀이로 안 봄
            continue
        out.add(v)
    return out


def repeat_sentences(h):
    """11-22(백로그 105): 숫자(연도·한 자리 제외)가 2개 이상인데 모두 같은 섹션 앞 문장이나 앞 본문 섹션에 이미 나온 문장.
    도입부 숫자는 본문에서 다시 설명해도 됨(예외), 표·한 줄 정리는 따로 점검하므로 뺌. → [(섹션 제목, '같은 섹션'|'앞 섹션', 문장)]"""
    h = re.sub(r"<table.*?</table>|<!--.*?-->", " ", h or "", flags=re.S)
    h = ONE_LINE.sub(" ", h)
    parts = re.split(r"(<h3[^>]*>.*?</h3>)", h, flags=re.S)
    seen, out, head = set(), [], None
    for p in parts:
        if p.startswith("<h3"):
            head = text_of(p)
            continue
        if head is None:            # 도입부
            continue
        sec = set()
        for sent in re.split(r"(?<=[.?!다])\s+", text_of(p)):
            n = _rep_tokens(sent)
            if len(n) >= 2 and n <= (seen | sec):
                out.append((head, "같은 섹션" if n <= sec else "앞 섹션", sent.strip()))
            sec |= n
        seen |= sec
    return out
