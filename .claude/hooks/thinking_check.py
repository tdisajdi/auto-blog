"""제안·판단이 담긴 답에 토론 요약이 없으면 멈추고 다시 쓰게 함(2026-11-25 사용자 '규칙을 계속 까먹는다').
왜: '모든 결정·제안·판단은 사슬·토론을 거친다'는 글 규칙이 재발함(L21 '왜 생각 안 하고 말해?', 11-25 '규칙 왜 무시해?').
글로 적은 규칙은 재발하고 장치로 막은 규칙(영어 답 - korean_reply.py)은 재발 0 → 같은 방식으로.
막는 조건: 한글 300자 이상 + 제안·판단 낱말 + 토론 흔적(반대·토론·찬반·확인한 것·확인 없음) 없음. 짧은 진행 알림·사실 답은 통과.
형식만 채우는 것까지 막지는 못함 - 그래서 '실제로 안 했으면 지금 하라'고 되돌린다.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from korean_reply import last_text  # noqa: E402

PROPOSE = re.compile(r"추천|제안|결론|최선|하는 게 (?:좋|맞)|어떨까|판단|하는 것이 좋|권합니다")
DEBATE = re.compile(r"반대|토론|찬반|확인한 것|확인 없음|실제로 확인")
# 12-01 L36: 토론 낱말만 채우고 '받는 사람'과 '방식을 바꾸는 안'을 건너뜀(기업 글 매달 갱신 제안 - 사용자가 후속 시리즈를 대신 냄).
OUTSIDE = re.compile(r"받는 사람")
ALT = re.compile(r"다른 방식")
# 12-02 사용자 '전부 줄여'(토큰): 작은 보고까지 형식을 채우려 답을 다시 써서 토큰이 듦 → 큰 결정(공개·삭제·돈·구조·규칙·새 기능)만 막음
BIG = re.compile(r"공개(?:할지| 여부|해도|하자|를 할)|삭제|지울|비용|유료|돈이|구조|워크플로|규칙(?:을|도|에서)? ?(?:바꾸|빼|넣|추가)|확장|새 (?:페이지|기능|글 종류)|사용자 제안")


def needs_debate(text):
    """빠진 것 목록(없으면 빈 목록 - 거짓)."""
    t = re.sub(r"```.*?```", " ", text, flags=re.S)
    if len(re.findall(r"[가-힣]", t)) < 300 or not PROPOSE.search(t) or not BIG.search(t):
        return []
    return [name for name, rx in (("찬반 토론", DEBATE), ("받는 사람", OUTSIDE), ("다른 방식", ALT)) if not rx.search(t)]


def main():
    try:
        inp = json.load(sys.stdin)
    except Exception:
        return 0
    if inp.get("stop_hook_active"):
        return 0
    try:
        text = last_text(inp.get("transcript_path") or "")
    except Exception:
        return 0
    missing = needs_debate(text) if text else []
    if missing:
        print(json.dumps({"decision": "block", "reason": (
            f"빠진 것: {', '.join(missing)}. "
            "'받는 사람: 검색자·독자·심사관이 어디서 무엇을 찾다가 이걸 보나, 누를까' 한 줄과 "
            "'다른 방식: 지금 방식 안에서 늘리기가 아니라 방식 자체를 바꾸는 안과 왜 고르거나 버렸나' 한 줄을 실제로 따져 보고 적으세요(L10·L36). "
            "제안·판단이 담긴 답인데 토론 요약이 없습니다(CLAUDE.md '결정할 때'). 사슬(DECISIONS 찾기·목표로 다시 쓰기·전제 의심·실제 확인·운영자라면 최선?)과 "
            "찬반 토론을 실제로 거쳤는지 보고, 안 했다면 지금 하세요. 답에는 찬성 핵심·반대 핵심(무엇을 확인했고 결과)·결론을 짧게 붙여 다시 쓰세요. "
            "확인할 게 없는 취향 문제면 '확인 없음'이라고 적습니다.")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
