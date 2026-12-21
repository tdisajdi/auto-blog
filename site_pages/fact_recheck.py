"""공개 글 사실 검증 다시 하기(2026-11-19 - 가벼운 모델 사실 검증으로 통과했던 글 뒷정리).

  python site_pages/fact_recheck.py <글번호>
그 글의 마지막 기록(logs)에서 [사실 자료]를 꺼내, 지금 사이트에 올라 있는 본문(사람 읽기 뒤 고친 판)을
좋은 모델로만 사실 검증한다(Gemini 1~2번). 글은 바꾸지 않는다. 결과는 lab/recheck/<번호>.json.
치명·중요가 나오면 lab/patches/<번호>.json 으로 고칠 곳을 Claude가 만든다(patch:번호).
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def strip_system(content):
    """시스템이 넣는 계산표·그래프는 검증 글에서 뺀다(11-21: 표 글자를 '작가가 표를 글로 썼다'로 '중요' 잘못 지적 - 글쓰기 때
    검토도 표 넣기 전 글을 봄). 표 숫자는 코드 계산이라 자료와 같음."""
    import re
    c = re.sub(r'<div class="ondo-calc".*?</table>.*?</div>', " ", content or "", flags=re.S)
    return re.sub(r'<figure class="ondo-chart".*?</figure>', " ", c, flags=re.S)


def with_data_date(facts, started_at):
    """12-01: 다시 검증은 몇 주 뒤에 도는데 자료 줄에는 '자료 받은 날 기준'만 있고 날짜가 없어,
    글의 'N월 N일 기준'(자료 받은 날)을 '지어낸 날짜'로 치명 판정함(854) → 기록의 받은 시각을 한국 날짜로 붙임."""
    from datetime import datetime, timedelta
    try:
        day = (datetime.fromisoformat(str(started_at)[:19]) + timedelta(hours=9)).strftime("%Y년 %-m월 %-d일")
    except Exception:
        return facts
    return f"[자료 받은 날] {day}(한국 시간) - 자료 줄의 '자료 받은 날 기준'·'지금'은 이 날짜\n" + facts


def main(pid):
    import requests
    import blog_engine as be
    from ondo.writing import desk, llm
    from ondo.checks import editlog
    from site_pages.publish_passed import passed_log, patches_in, plain
    h = {"Authorization": f"Bearer {be.WP_OAUTH_TOKEN}"}
    r = requests.get(f"https://public-api.wordpress.com/rest/v1.1/sites/{be.WP_SITE_ID}/posts/{pid}", headers=h,
                     params={"context": "edit", "fields": "ID,title,status,content,slug"}, timeout=30)
    if not r.ok:
        print("글 받기 실패:", r.status_code)
        return 1
    j = r.json()
    f, _ok, _score = passed_log(pid, j.get("slug"))
    alt = os.path.join(ROOT, "lab", "patches", f"{pid}.facts.txt")
    if f:
        d = json.load(open(f, encoding="utf-8"))
    elif os.path.exists(alt):    # 12-08: 실행 기록이 없을 때(870) 회장이 company-facts 결과로 만든 자료로 검증
        d = {"facts": open(alt, encoding="utf-8").read(), "article_type": "company", "category": ""}
        f = alt
        print(f"ℹ️ 실행 기록 없음 - {os.path.basename(alt)} 자료로 검증")
    else:
        print("기록(logs) 없음 - 사실 자료를 몰라 검증 못 함(lab/patches/<번호>.facts.txt를 만들면 그걸로 검증)")
        return 1
    facts = with_data_date(d.get("facts") or "", d.get("started_at"))
    if f != alt and os.path.exists(alt):   # 12-22 756: 상록 보강 새 자료(기준일 붙은 dry 줄)를 실행 기록 자료 뒤에 - 없으면 새 숫자가 '자료에 없음' 치명
        facts += "\n\n[보강 때 더한 자료 - 숫자마다 문장에 기준일이 있음]\n" + open(alt, encoding="utf-8").read()
        print(f"ℹ️ {os.path.basename(alt)}도 함께 대조")
    html = f"<h1>{j['title']}</h1>" + strip_system(j["content"])
    text = desk.review_text(html)
    common = desk.prompt("review_common", today=desk._today(), text=text)
    log = editlog.EditLog(d.get("article_type", "guide"), f"recheck-{pid}", j["title"])
    p = desk.prompt("review_fact", category_label=d.get("category") or "", facts=facts, must="") + common
    res = llm.call(p, step="사실 다시 검증", log=log, tier="strong_only", json_out=True, thinking=8192)
    data = llm.parse_json(res.text)
    if not isinstance(data, dict):
        print("좋은 모델이 답하지 않음(503 등) - 나중에 다시")
        return 1
    norm = desk._norm(text)
    issues = [it for it in data.get("issues") or [] if isinstance(it, dict) and desk._quote_found(it.get("quote", ""), norm)]
    out = {"post": pid, "status": j["status"], "model": res.model, "log": os.path.basename(f), "issues": issues,
           "patch_applied": bool(patches_in(pid, plain(j["content"])))}   # 11-20: 고친 글을 봤다는 증거(공개 두 번째 길에 씀)
    os.makedirs(os.path.join(ROOT, "lab", "recheck"), exist_ok=True)
    open(os.path.join(ROOT, "lab", "recheck", f"{pid}.json"), "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=1))
    serious = [i for i in issues if i.get("severity") in ("치명", "중요")]
    print(f"사실 다시 검증({res.model}): 지적 {len(issues)}개, 치명·중요 {len(serious)}개")
    for i in issues:
        print(f" - [{i.get('severity')}] {str(i.get('quote'))[:60]} → {str(i.get('problem'))[:120]}")
    return 0


if __name__ == "__main__":
    ids = [a for a in sys.argv[1:] if a.isdigit()]      # 11-24: 여러 글 한 번에(fact-recheck:701,705)
    sys.exit(max(main(a) for a in ids) if ids else (print(__doc__) or 1))
