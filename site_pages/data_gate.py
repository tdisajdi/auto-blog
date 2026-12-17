"""아침 추천 자료 점검(12-17 자동 운영): 지부에 맡기기 전에 작가가 받을 자료(dry)를 깃허브가 미리 뽑아 기계적 오류를 찾는다.

  python site_pages/data_gate.py      pending_recommendation.json의 추천을 dry로 돌려 data_check를 적음(이미 적었으면 건너뜀)
왜: 12-17 IVV vs TIGER 미국S&P500 - 지부 세션이 자료를 읽고서야 '+nan%'·거짓 '기초지수가 다름'·달러/원화 섞인 비교를 찾음
    (지부 토큰·회장 토큰을 쓴 뒤). 이런 것은 판단이 아니라 글자 검사라 코드가 먼저 본다.
결과: pending["data_check"] = {"at", "ok", "issues"}. 문제가 있으면 텔레그램. 회장은 ok가 아니면 맡기기 전에 코드부터 고친다(ROUTINE).
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PENDING = os.path.join(ROOT, "pending_recommendation.json")


def issues_in(text, tickers):
    """dry 출력 글에서 기계적 오류 목록."""
    out = []
    if "===== 자료만 보기" not in text:
        return ["자료 뽑기 실패(dry 출력에 자료 칸 없음) - 실행 기록 확인"]
    if re.search(r"[+-]?nan%|: nan\b", text):
        out.append("수익률·숫자에 nan")
    overseas = [t for t in tickers if not t.upper().endswith((".KS", ".KQ"))]
    domestic = [t for t in tickers if t.upper().endswith((".KS", ".KQ"))]
    if overseas and "기초지수가 다름" in text:
        out.append("해외 상장 분류명(Large Blend 등)을 지수로 보고 '기초지수가 다름'")
    if overseas and domestic and "[같은 기간 비교" in text and "원화로 바꾼" not in text:
        out.append("달러·원화 가격을 같은 기준처럼 비교(원화 환산 없음)")
    for m in re.findall(r"[^\n]*(?:분할·합병 반영 여부 확인|수익률이 똑같이)[^\n]*", text):
        out.append("수익률 이상: " + m.strip()[:120])
    if re.search(r"운용보수\(연\): (?:정보 없음|N/A|-)\s*$", text, re.M):
        out.append("운용보수 없음")
    return out


def main():
    if not os.path.exists(PENDING):
        print("추천 없음")
        return 0
    p = json.load(open(PENDING, encoding="utf-8"))
    tk = str(p.get("ticker") or "")
    if p.get("taken") or p.get("data_check") or not tk or ":" in tk:
        print("점검할 새 추천 없음(맡김·이미 점검·설명 글)")
        return 0
    tickers = [t.strip() for t in tk.split(",") if t.strip()]
    try:
        r = subprocess.run([sys.executable, "etf_auto.py", "--topic", f"dry:{tk}"], cwd=ROOT,
                           capture_output=True, text=True, timeout=900)
        text = (r.stdout or "") + (r.stderr or "")
    except subprocess.TimeoutExpired:
        text = ""
    found = issues_in(text, tickers)
    p = json.load(open(PENDING, encoding="utf-8"))      # 도는 사이 바뀌었을 수 있어 다시 읽음
    if p.get("ticker") != tk:
        print("도는 사이 추천이 바뀜 - 적지 않음")
        return 0
    p["data_check"] = {"at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "ok": not found, "issues": found}
    json.dump(p, open(PENDING, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"[자료 점검] {tk}: {'통과' if not found else '문제 ' + str(len(found)) + '개'}")
    for f in found:
        print("  -", f)
    if found:
        try:
            import blog_engine as be
            be._telegram_send_message(f"⚠️ 오늘 추천 자료 점검: {p.get('label') or tk}\n" + "\n".join("- " + f for f in found)
                                      + "\n(회장이 코드부터 고친 뒤 지부에 맡김)")
        except Exception as e:
            print("알림 실패:", type(e).__name__)
    return 0


if __name__ == "__main__":
    sys.exit(main())
