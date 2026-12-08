"""12-08 870: 실행 상태 저장(git_push_retry.sh)이 JSON 기록 파일 충돌을 못 풀어 5번 다 실패 - 글은 바뀌었는데 실행 기록·표지 배정이 사라짐.
git 합치기 도우미(merge driver): 공통 조상(O)·우리(A)·상대(B)를 받아 B가 바꾼 것만 A 위에 얹는다.
사전은 키별(B가 바꾼 키는 B 값, B가 지운 키는 지움), 목록은 B가 더한 항목 더하고 B가 뺀 항목 뺌. 못 읽으면 1(보통 충돌로 둠).
사용: python site_pages/json_merge.py %O %A %B  (결과는 %A에 씀)"""
import json, sys


def _k(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=False)


def merge(o, a, b):
    if isinstance(a, dict) and isinstance(b, dict):
        o = o if isinstance(o, dict) else {}
        out = dict(a)
        for k in set(o) | set(b):
            if k not in b:
                out.pop(k, None)                                  # B가 지움
            elif k not in o or _k(o[k]) != _k(b[k]):
                out[k] = merge(o.get(k), a[k], b[k]) if k in a and k in o else b[k]   # B가 더하거나 바꿈
        return out
    if isinstance(a, list) and isinstance(b, list):
        o = o if isinstance(o, list) else []
        ok, bk = {_k(x) for x in o}, {_k(x) for x in b}
        out = [x for x in a if _k(x) not in ok or _k(x) in bk]      # B가 뺀 것 뺌
        have = {_k(x) for x in out}
        out += [x for x in b if _k(x) not in ok and _k(x) not in have]   # B가 더한 것 더함
        return out
    return b if _k(a) == _k(o) else a                               # 한쪽만 바꿨으면 그쪽, 둘 다면 우리(A)


def main(po, pa, pb):
    try:
        o = json.load(open(po, encoding="utf-8")) if open(po, encoding="utf-8").read().strip() else None
        a, b = json.load(open(pa, encoding="utf-8")), json.load(open(pb, encoding="utf-8"))
    except Exception:
        return 1
    lines = open(pa, encoding="utf-8").read().split("\n")
    indent = (len(lines[1]) - len(lines[1].lstrip(" ")) or None) if len(lines) > 1 and lines[0] in ("{", "[") else None
    with open(pa, "w", encoding="utf-8") as f:
        json.dump(merge(o, a, b), f, ensure_ascii=False, indent=indent)
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
