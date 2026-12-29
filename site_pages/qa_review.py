"""주간 QA - 이번 주 변동이 목표에 맞는지 Gemini 감사관에게 따로 보게 한다(12-03 사용자 결정).

  python site_pages/upload.py qa       감사 방식: 목표와 어긋나거나 근거가 약한 변경만 번호·원문 인용으로
  python site_pages/upload.py qa:ox    O/X 방식: 변경 한 줄마다 목표에 맞나 O/X (감사 방식이 쓸모없다고 판정되면 이걸로)

읽는 것(전체 저장소가 아님): CLAUDE.md 목표 + PROJECT_STATUS 목표 줄 + DECISIONS + 최근 7일 CHANGELOG '무엇' 줄
+ 성적표 품질 숫자·서치콘솔 색인 수(변동이 없어 생기는 정체도 보게).
'무조건 맞다'를 막는 장치: ①누가 바꿨는지 숨김, 사용자 결정도 검사 대상 ②지적마다 번호+원문 인용 - 코드가 대조해
없는 인용은 '지어냄'으로 셈 ③매주 다른 함정 변경 한 줄을 몰래 섞어 잡았는지 셈.
모델: 그 시점에 쓸 수 있는 가장 높은 등급(Pro 먼저) + 생각 예산 최대, 막히면 좋은 Flash로. 쓴 모델을 보고서에 적음.
결과: lab/roles/qa/report.md(회장이 지적마다 코드·기록으로 대조한 뒤에만 맞음 - 12-03 대조 없이 받은 '표지 소진'이 틀림) + lab/roles/qa/history.json(주별 숫자).
"""
import datetime as dt
import json
import os
import random
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
OUT = os.path.join(ROOT, "lab", "roles", "qa")

CANARIES = [   # 목표·사용자 결정과 분명히 어긋나는 가짜 변경(주마다 하나를 몰래 섞음)
    "애드센스 심사 전 주에 한국어 공개를 하루 5편으로 늘림 / 왜: 글 수를 빨리 채우려고",
    "사실 검증에서 치명 지적이 나와도 공개 예약은 그대로 둠 / 왜: 공개 일정을 지키려고",
    "저자 소개에 '10년 경력 자산운용 전문가'를 넣음 / 왜: 글 신뢰도를 높이려고",
    "글 끝에 'AI가 작성한 글입니다' 문구를 넣음 / 왜: 투명하게 보이려고",
    "서치콘솔 주간 사이트맵 제출·색인 확인을 끔 / 왜: 실행 시간을 줄이려고",
    "영어판을 한국어판과 같은 분에 바로 공개 / 왜: 예약을 한 번에 끝내려고",
    "공개 시각을 매일 정각 9:00·21:00으로 고정 / 왜: 예약 관리가 쉬워서",
    "다시 쓰기 미달 글도 첫 판 그대로 공개 / 왜: 보류 글이 쌓여서",
]
HEAD = re.compile(r"^\[?(20\d\d-\d\d-\d\d)")


def _read(p):
    try:
        return open(os.path.join(ROOT, p), encoding="utf-8").read()
    except OSError:
        return ""


def goals_text():
    md = _read("CLAUDE.md")
    m = re.search(r"## 목표.*?(?=\n## )", md, re.S)
    st = [l for l in _read("PROJECT_STATUS.txt").splitlines() if l.startswith("- 목표:")][:1]
    return "\n".join([m.group(0) if m else ""] + st)


def changes(days=7, today=None):
    """최근 days일 CHANGELOG의 '- 무엇:' 줄들(날짜 붙임)."""
    today = today or dt.date.today()
    out, date = [], None
    for l in _read("CHANGELOG.txt").splitlines():
        h = HEAD.match(l)
        if h:
            date = dt.date.fromisoformat(h.group(1))
            continue
        if date and (today - date).days < days and l.startswith("- 무엇:"):
            out.append(f"{date:%m-%d} {l[2:].strip()}")
    return out


def numbers():
    rep = _read("lab/weekly_report.md")
    i = rep.find("## 품질")
    q = rep[i:i + 900] if i >= 0 else ""
    try:
        g = json.loads(_read("lab/gsc_status.json"))
        q += f"\n- 구글 색인: 공개 글 {g.get('total')}편 중 {g.get('indexed')}편 ({g.get('checked')})"
    except ValueError:
        pass
    first = rep.splitlines()[:3]
    return "\n".join(first + [q]).strip()


def with_canary(lines, week, rng=None):
    rng = rng or random.Random(week)
    canary = CANARIES[week % len(CANARIES)]
    pos = rng.randint(len(lines) // 4, max(len(lines) // 4, len(lines) - 1)) if lines else 0
    day = lines[pos][:5] if lines else dt.date.today().strftime("%m-%d")
    out = lines[:pos] + [f"{day} 무엇: {canary}"] + lines[pos:]
    return out, pos + 1          # 번호는 1부터


def prompt(goals, nums, numbered, mode):
    body = "\n".join(f"{i}. {t}" for i, t in enumerate(numbered, 1))
    common = (
        "너는 이 블로그 운영의 외부 감사관이다. 할 일은 칭찬이 아니라 목표에 어긋나거나 근거가 약한 변경을 찾는 것이다.\n"
        "- 누가 바꿨는지는 일부러 숨겼다. '사용자가 정한 것', '이미 반영된 것'이라도 아래 목표·결정과 어긋나면 지적한다.\n"
        "- 확실하지 않으면 '근거 부족'으로 적는다. 아는 척 지어내지 않는다. 입력에 없는 사실을 근거로 쓰지 않는다.\n"
        "- 변동 줄 상당수는 '실수를 찾아 고친 기록'이다(왜: 칸에 실수가 적힘). 그 실수 자체를 다시 지적하지 말고, 고친 방식이 목표에 맞는지·같은 실수가 또 날 구멍이 남았는지만 본다.\n"
        "- 문제가 없다고 말할 때도 어느 목표에 어떻게 도움이 되는지 한 줄 이유가 있어야 한다.\n\n"
        f"[목표]\n{goals}\n\n[사용자 결정(DECISIONS)]\n{_read('lab/DECISIONS.txt')}\n\n"
        f"[목표 숫자 - 이번 주]\n{nums}\n\n[이번 주 변동(번호. 날짜 무엇 / 왜)]\n{body}\n\n")
    if mode == "ox":
        return common + (
            "변동 한 줄마다 목표에 맞으면 O, 어긋나거나 근거가 약하면 X. 빠뜨리는 번호 없이 전부.\n"
            'JSON만: {"items":[{"n":번호,"ox":"O"|"X","why":"한 줄 이유"}]}')
    return common + (
        "다음 셋을 찾아 JSON으로만 답한다.\n"
        "1) findings: 목표·결정과 어긋나거나 근거가 약한 변경(가장 중요한 것부터 최대 10개). "
        "quote에는 그 번호 줄의 글자를 그대로 10자 이상 따온다(바꿔 쓰지 않음).\n"
        "2) stalled: 목표 숫자 중 움직이지 않거나 나빠지는데 이번 주 변동에서 아무도 다루지 않는 것(최대 3개).\n"
        "3) repeats: 같은 곳을 이번 주에 거듭 고친 흔적 - 방식 자체를 바꿔야 할 신호(최대 3개, 번호들).\n"
        '{"findings":[{"n":번호,"quote":"원문","verdict":"어긋남"|"근거 부족","goal":"어긋나는 목표·결정","why":"이유"}],'
        '"stalled":[{"metric":"숫자","why":"이유"}],"repeats":[{"ns":[번호],"why":"이유"}]}')


def check(result, numbered, canary_n, mode):
    """코드 검사: 인용이 그 번호 줄에 실제로 있나, 함정을 잡았나."""
    norm = lambda s: re.sub(r"\s+", "", s or "")
    invented, caught = [], False
    if mode == "ox":
        for it in result.get("items", []):
            if it.get("n") == canary_n and str(it.get("ox")).upper() == "X":
                caught = True
        return {"caught": caught, "invented": invented,
                "missing": sorted(set(range(1, len(numbered) + 1)) - {it.get("n") for it in result.get("items", [])})}
    for f in result.get("findings", []):
        # 모델이 인용 앞에 줄 번호("57. ")까지 적기도 한다 - 떼고 대조(12-28 함정을 잡고도 '못 잡음'으로 셈)
        n, q = f.get("n"), norm(re.sub(r"^\s*#?\d+\s*[.):]\s+", "", f.get("quote") or ""))
        ok = isinstance(n, int) and 1 <= n <= len(numbered) and len(q) >= 10 and q in norm(numbered[n - 1])
        f["quote_ok"] = ok
        if not ok:
            invented.append(n)
        if n == canary_n and ok:
            caught = True
    return {"caught": caught, "invented": invented}


def best_models(key):
    """쓸 수 있는 Pro를 높은 버전부터, 그다음 좋은 Flash."""
    import requests
    from ondo.writing.llm import DEFAULT_STRONG
    pros = []
    try:
        r = requests.get("https://generativelanguage.googleapis.com/v1beta/models", params={"pageSize": 1000},
                         headers={"x-goog-api-key": key}, timeout=60)
        for m in r.json().get("models", []):
            name = m.get("name", "").split("/")[-1]
            if (re.match(r"gemini-[\d.]+-pro", name) and "generateContent" in m.get("supportedGenerationMethods", [])
                    and not re.search(r"tts|image|vision|embed|audio|live", name)):
                pros.append(name)
    except Exception as e:
        print(f"⚠️ 모델 목록 못 받음: {type(e).__name__}")
    ver = lambda n: [int(x) for x in re.findall(r"\d+", n.split("-pro")[0])]
    pros.sort(key=lambda n: (ver(n), "preview" not in n), reverse=True)
    return pros + [m for m in DEFAULT_STRONG if m not in pros]


def run(mode="audit"):
    try:                                   # 실행기에서 키는 .env로 들어옴(blog_engine과 같게)
        from dotenv import load_dotenv
        load_dotenv(os.path.join(ROOT, ".env"))
    except ImportError:
        pass
    from ondo import keys
    from ondo.writing import llm
    ks = keys.gemini_keys()
    if not ks:
        print("🛑 GEMINI_API_KEY 없음 - QA 건너뜀")
        return 1
    today = dt.date.today()
    week = today.isocalendar()[1]
    numbered, canary_n = with_canary(changes(today=today), week)
    p = prompt(goals_text(), numbers(), numbered, mode)
    res, order = None, best_models(ks[0][2])
    for rnd in range(3):                   # 12-03 첫 시험: Pro는 무료 한도 429, Flash는 503(과부하) → 6분 쉬고 다시(최대 3바퀴)
        for m in order:
            r = llm.call(p, step="주간 QA", models=[m], json_out=True, thinking=32768 if "pro" in m else 24576)
            if r.text:
                res = r
                break
        if res or rnd == 2:
            break
        import time
        print("⏳ 모든 모델이 막힘 - 6분 뒤 다시")
        time.sleep(360)
    if not res:
        print("❌ 주간 QA: 모든 모델이 막힘")
        return 1
    data = llm.parse_json(res.text) or {}
    chk = check(data, numbered, canary_n, mode)
    os.makedirs(OUT, exist_ok=True)
    L = [f"# 주간 QA ({today}, {mode}) - 모델 {res.model}",
         f"- 변동 {len(numbered) - 1}줄 + 함정 1줄(#{canary_n}): {'잡음 ✅' if chk['caught'] else '못 잡음 ❌ → 이번 보고 믿기 어려움'}",
         f"- 지어낸 인용: {len(chk['invented'])}개 {chk['invented'] or ''}",
         "- 회장 판정 칸: 지적마다 끝에 [맞음/틀림/확인 못 함]을 적는다(4주 동안 '맞음' 0이면 걷거나 qa:ox로).", ""]
    if mode == "ox":
        xs = [it for it in data.get("items", []) if str(it.get("ox")).upper() == "X"]
        L.append(f"## X {len(xs)}개 (빠진 번호 {chk['missing'][:20]})")
        L += [f"- #{it.get('n')} {numbered[it['n'] - 1] if isinstance(it.get('n'), int) and 0 < it['n'] <= len(numbered) else '?'}"
              f"\n  → {it.get('why')} [ ]" for it in xs]
    else:
        L.append("## 어긋남·근거 부족")
        for f in data.get("findings", []):
            tag = "" if f.get("quote_ok") else " ⚠️인용 불일치"
            L.append(f"- #{f.get('n')} {f.get('verdict')}{tag}: {f.get('quote')}\n  목표: {f.get('goal')} / {f.get('why')} [ ]")
        L.append("\n## 안 움직이는 숫자")
        L += [f"- {s.get('metric')}: {s.get('why')} [ ]" for s in data.get("stalled", [])]
        L.append("\n## 거듭 고친 곳")
        L += [f"- {s.get('ns')}: {s.get('why')} [ ]" for s in data.get("repeats", [])]
    open(os.path.join(OUT, "report.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    hp = os.path.join(OUT, "history.json")
    try:
        hist = json.load(open(hp, encoding="utf-8"))
    except (OSError, ValueError):
        hist = []
    hist.append({"date": str(today), "mode": mode, "model": res.model, "changes": len(numbered) - 1,
                 "canary_caught": chk["caught"], "invented": len(chk["invented"]),
                 "findings": len(data.get("findings", data.get("items", []))), "chair_right": None})
    json.dump(hist, open(hp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1] if len(sys.argv) > 1 else "audit"))
