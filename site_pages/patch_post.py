"""공개 글의 문장 몇 개만 정확히 고치기(2026-11-19) - 사람 읽기에서 찾은 사실 오류·설명 부족을 글 전체 다시 쓰기(Gemini 20번 넘게) 없이 고친다.

  python site_pages/patch_post.py <글주소slug>
lab/patches/<slug>.json = [{"old": "원문 그대로", "new": "바꿀 문장", "why": "이유"}, ...]
- old는 글 본문에 정확히 한 번 있어야 한다(없거나 여러 번이면 아무것도 안 바꾸고 멈춤).
- 공개 상태·제목·주소는 그대로, 본문만 바꾼다. 새 숫자를 넣으면 멈춤(고치기에서 숫자를 지어내지 않게).
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def table_px(t):
    """표가 휴대폰에서 차지할 어림 폭(px). 12-27: 705·873·1739에서 오른쪽 칸이 잘림(실제 409px → 어림 426, 342px에 맞던 표는 402까지)."""
    px = lambda x: sum(15 if ord(c) > 0x1100 else 9 for c in x)
    width = {}
    for r in re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S):
        for i, (k, c) in enumerate(re.findall(r"<t([hd])\b[^>]*>(.*?)</t[hd]>", r, re.S)):
            c = re.sub(r"<[^>]+>", " ", c).replace("&amp;", "&").strip()
            width[i] = max(width.get(i, 0), 24 + (px(c) if k == "h" else max([px(x) for x in c.split()] or [0])))
    return sum(width.values())


def apply(content, patches, facts=""):
    """(새 본문, 문제 목록). facts: 그 글을 쓸 때 받은 계산 자료 - 여기 있는 숫자는 고칠 때 넣어도 됨(11-21 873)."""
    probs = []
    nums = lambda t: {x.rstrip(".,") for x in re.findall(r"\d[\d,.]*", t or "")}    # 12-29: '28.7,'·'1980.'처럼 문장부호가 붙으면 자료에 있는 숫자도 새 숫자로 봄(2번째)
    facts_nums = nums(facts)
    def _done_later(k, text):
        """11-22: 나중 고침이 k번 고침의 새 문구를 통째로(11-24: 또는 그 일부를) 덮어썼고, 그 나중 고침도 이미 들어갔거나 또 덮어쓰였나(여러 번 겹쳐도 따라감)."""
        nk = patches[k].get("new")
        for j in range(k + 1, len(patches)):
            q = patches[j]
            if nk and (nk in q.get("old", "") or (len(q.get("old", "")) >= 8 and q["old"] in nk)) and q.get("new") and (q["new"] in text or _done_later(j, text)):
                return True
        return False
    for k, p in enumerate(patches):
        if p.get("applied"):
            continue        # 11-24: 이미 글에 들어간 고침(성공한 실행이 표시) - 823·865·873이 옛 고침 때문에 세 번 멈춤(L17 재발 → 코드로)
        n = content.count(p["old"])
        if n == 0 and p.get("new") and p["new"] not in content and _done_later(k, content):
            continue        # 11-22: 나중 고침이 이 고침의 새 문구를 통째로 덮어씀(정리 섹션 새로 쓰기) - 이미 지나간 고침
        if n == 0 and p.get("new") and content.count(p["new"]) == 1:
            continue        # 이미 들어간 고침(11-21: 같은 파일에 다음 판 고침을 이어 붙일 수 있게)
        if p.get("new") and p["old"] in p["new"] and p["new"] in content:
            continue        # 11-21 873·857: 새 문구가 옛 문구를 품는 고침(앞뒤에 덧붙이기)은 다시 돌리면 또 덧붙음 → 이미 들어갔으면 건너뜀
        if n == 0 and not p.get("new"):
            continue        # 11-21 873: 지우기 고침이 이미 들어감(지운 덩어리는 다시 찾을 수 없음)
        if n != 1:
            probs.append(f"'{p['old'][:40]}…' 이 {n}번 있음(정확히 1번이어야 함)")
            continue
        wide = [t for t in re.findall(r"<table.*?</table>", p.get("new") or "", re.S) if t not in p["old"] and table_px(t) > 415]
        if wide:
            probs.append(f"표가 휴대폰(390px)에서 잘림(어림 {table_px(wide[0])}px, 415까지): 칸을 줄이거나 표를 둘로 나누거나 머리글을 짧게 - {re.sub(r'<[^>]+>', ' ', wide[0])[:60]}")
            continue
        _nohref = lambda t: re.sub(r'href="[^"]*"', "", t)    # 11-21: 링크 주소 속 날짜(2026/11/19)는 글 숫자가 아님
        new_nums = nums(_nohref(p["new"])) - nums(_nohref(content)) - facts_nums
        if new_nums:   # 11-22 852: '1,080,000원' → '108만 원'처럼 단위만 바꾼 같은 값은 새 숫자가 아님
            have = re.sub(r"[,\s]", "", _nohref(content) + " " + (facts or ""))
            def _same_value(x):
                m = re.search(re.escape(x) + r"\s*(만|억)", p["new"])
                if not m:
                    return False
                v = float(x.replace(",", "")) * (10000 if m.group(1) == "만" else 100000000)
                return v.is_integer() and str(int(v)) in have
            new_nums = {x for x in new_nums if not _same_value(x)}
        if new_nums:
            probs.append(f"새 숫자가 들어감: {sorted(new_nums)} - 고치기에서 숫자를 더하지 않음")
            continue
        content = content.replace(p["old"], p["new"])
    return content, probs


def _facts_for(pid):
    """11-21: 그 글의 계산 자료(실행 기록 facts). 사실 다시 검증 기록(lab/recheck/<번호>.json)의 log 이름으로 찾음. 없으면 ""."""
    import glob
    try:
        log = json.load(open(os.path.join(ROOT, "lab", "recheck", f"{pid}.json"), encoding="utf-8")).get("log")
        for f in glob.glob(os.path.join(ROOT, "logs", "*", log or "-")):
            return json.load(open(f, encoding="utf-8")).get("facts") or ""
    except Exception:
        pass
    # 12-03 832: 다시 쓰기가 recheck 파일을 치운 뒤엔 위에서 못 찾음 → 그 글 주소(?p=번호)로 끝난 가장 최근 실행 기록
    for f in sorted(glob.glob(os.path.join(ROOT, "logs", "*", "*.json")), key=os.path.getmtime, reverse=True):
        try:
            d = json.load(open(f, encoding="utf-8"))
            if str((d.get("result") or {}).get("url", "")).endswith(f"?p={pid}") and d.get("facts"):
                return d["facts"]
        except Exception:
            continue
    return ""


JUDGE = re.compile(r"다시 볼 때|볼 때는|보면 됩니다|가늠할 수|판단 기준|기준으로 삼|할 때는[^.]{0,80}(같이 |함께 |먼저 )?보")   # 12-02 846: '다시 비교할 때는 … 같이 보면'도 기준 문장


def judgment_lost(before, after):
    """12-01: 고침이 정리의 판단 기준 문장(G '모든 글이 꼭 답할 질문')을 지우고 본문에 하나도 안 남기면 막음.
    854·870에서 2번(11-22 옛 고침이 정리의 기준 목록을 지움 - 지부 IMPROVE)."""
    if JUDGE.search(re.sub(r"<[^>]+>", " ", before or "")) and not JUDGE.search(re.sub(r"<[^>]+>", " ", after or "")):
        return ["판단 기준 문장(다시 볼 때 무엇을 보나)이 고침으로 모두 사라짐 - 본문 섹션에 하나 남기기(G)"]
    return []


def main(slug):
    import requests
    import blog_engine as be
    patches = json.load(open(os.path.join(ROOT, "lab", "patches", f"{slug}.json"), encoding="utf-8"))
    h = {"Authorization": f"Bearer {be.WP_OAUTH_TOKEN}"}
    base = f"https://public-api.wordpress.com/rest/v1.1/sites/{be.WP_SITE_ID}/posts/"
    ref = slug if slug.isdigit() else "slug:" + slug        # 글번호 또는 글 주소
    r = requests.get(base + ref, headers=h, params={"context": "edit", "fields": "ID,status,content,excerpt,URL,title"}, timeout=30)
    if not r.ok:
        print("글 받기 실패:", r.status_code, r.text[:200])
        return 1
    j = r.json()
    # 11-19: "field": "excerpt"면 요약문(첫 화면 카드·검색 설명에 보이는 글)을 고침 - 본문만 고치고 요약문에 깨진 표기가 남았던 일
    body_p = [p for p in patches if p.get("field", "content") == "content"]
    ex_p = [p for p in patches if p.get("field") == "excerpt"]
    ti_p = [p for p in patches if p.get("field") == "title"]          # 11-21: 제목도 고칠 수 있게(새 숫자 금지 같음)
    bad = [p for p in patches if not p.get("applied") and p.get("field", "content") not in ("content", "excerpt", "title")]
    if bad:   # 12-18 1595: field "body"가 어느 목록에도 안 들어가 조용히 빠졌는데 '고침 1곳'으로 보고됨 → 모르는 칸은 멈춤
        print("고치지 않음: 모르는 field", sorted({p.get("field") for p in bad}), "- content·excerpt·title 중 하나")
        return 1
    facts = _facts_for(str(j["ID"]))
    _fx = os.path.join(ROOT, "lab", "patches", f"{slug}.facts.txt")   # 12-08: 공시 대조로 바뀐 숫자(코드 실행 결과)를 고칠 때 넣을 수 있게
    if os.path.exists(_fx):
        facts = (facts or "") + "\n" + open(_fx, encoding="utf-8").read()
    new, probs = apply(j["content"], body_p, facts) if body_p else (j["content"], [])
    # 12-02 1136: 제목·요약문 숫자는 본문·계산 자료에 있으면 지어낸 게 아님(상품 이름 'TOP2'·'1Q'·'3종'에서 멈춤)
    _base = j["content"] + " " + (facts or "")
    new_ex, probs2 = apply(j.get("excerpt") or "", ex_p, _base) if ex_p else (None, [])
    new_ti, probs3 = apply(j.get("title") or "", ti_p, _base) if ti_p else (None, [])
    probs += probs2 + probs3
    probs += judgment_lost(j["content"], new)
    if probs:
        print("고치지 않음:")
        for p in probs:
            print(" -", p)
        return 1
    data = {}
    if body_p:
        data["content"] = new
    if ex_p:
        data["excerpt"] = new_ex
    if ti_p:
        data["title"] = new_ti
    r2 = requests.post(base + str(j["ID"]), headers=h, data=data, timeout=60)
    after = (r2.json() or {}).get("status") if r2.ok else r2.text[:200]
    fresh = [p for p in patches if not p.get("applied")]
    print(f"고침 {len(fresh)}곳(이미 들어간 {len(patches) - len(fresh)}곳 건너뜀): {r2.status_code} 상태 {j['status']}→{after} {j.get('URL')}")
    for p in fresh:
        print(" -", p.get("why", ""))
    ok = r2.ok and after == j["status"]
    if ok:      # 11-24: 들어간 고침에 표시 → 다음 실행은 그 줄을 보지 않음(워크플로가 lab/patches를 커밋)
        for p in patches:
            p["applied"] = True
        path = os.path.join(ROOT, "lab", "patches", f"{slug}.json")
        open(path, "w", encoding="utf-8").write(json.dumps(patches, ensure_ascii=False, indent=1) + "\n")
    return 0 if ok else 1


if __name__ == "__main__":
    if len(sys.argv) == 2 and re.fullmatch(r"\d+(-\d+)+", sys.argv[1]):   # 11-24: 여러 글 한 번에(patch:701-705-756)
        sys.exit(max(main(s) for s in sys.argv[1].split("-")))
    sys.exit(main(sys.argv[1]) if len(sys.argv) == 2 else (print(__doc__) or 1))
