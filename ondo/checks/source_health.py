"""자료원 건강 점검(12-12 사용자 결정): 바깥 자료원을 하루 한 번 가볍게 불러 보고 성공·실패를 센다.

  python -m ondo.checks.source_health

기준(DECISIONS 12-12):
- 3번 연속 실패(매일 아침 실행 기준) → 직접 만든 도구로 바꾸는 작업을 시작(회장에게 텔레그램 + 실행 요약 ❌).
- 2주 안에 5번 실패 → 필수 조건이 아니라 사용자에게 알림만(텔레그램).
- 첫 실패부터 하는 일(예비 자료원·빈 칸 알림·틀린 숫자 공개 멈춤)은 각 기능에 그대로 - 이 점검과 별개.
상태는 기존 schedule_state.json의 "source_health" 칸(새 기록 파일 없음). 같은 날 두 번 돌면 그날 결과를 덮어씀. 같은 알림은 7일에 한 번.
"""
import datetime as dt
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
STATE = os.path.join(ROOT, "schedule_state.json")
KST = dt.timezone(dt.timedelta(hours=9))


def _yahoo():
    import yfinance as yf
    h = yf.Ticker("SPY").history(period="5d")
    return not h.empty and h["Close"].dropna().size > 0


def _naver_chart():
    from ondo.boll import NAVER_SYM, naver_days
    return len(naver_days(NAVER_SYM["^KS11"], 10)) > 0     # 12-12 처음 '^KS11'을 그대로 넣어 첫 점검이 거짓 실패


def _naver_etf():
    from ondo.etf.universe import _naver_etf_basic
    name, hold = _naver_etf_basic("069500")
    return bool(name) and len(hold) >= 5


def _eia():
    if not os.environ.get("EIA_API_KEY", "").strip():
        return None                      # 키 없음 = 점검 안 함(실패로 세지 않음)
    from topic_engine import _eia_weekly
    return bool(_eia_weekly("oil"))


def _kosis():
    from topic_engine import KOSIS_TABLES, _kosis_key, kosis_data
    if not _kosis_key():
        return None
    rows, _ = kosis_data(**{k: KOSIS_TABLES[0][k] for k in ("org", "tbl", "prd", "n")})
    return bool(rows)


def _dart():
    from ondo import dart
    if not dart._key():
        return None
    return bool(dart.corp_code("005930"))


PROBES = [("Yahoo 시세", _yahoo), ("네이버 지수", _naver_chart), ("네이버 ETF 구성", _naver_etf),
          ("EIA 원유", _eia), ("KOSIS 통계", _kosis), ("DART 공시", _dart)]


def judge(hist, today, alerted):
    """hist: [[날짜, True/False], ...] 오래된 순. → (알림 종류 목록). alerted: {종류: 마지막 알림 날짜}."""
    out = []
    last3 = [ok for _, ok in hist[-3:]]
    d14 = (dt.date.fromisoformat(today) - dt.timedelta(days=13)).isoformat()
    fails14 = sum(1 for d, ok in hist if d >= d14 and not ok)
    if len(last3) == 3 and not any(last3):
        out.append("3연속")
    if fails14 >= 5:
        out.append("2주5번")
    recent = lambda k: alerted.get(k) and (dt.date.fromisoformat(today) - dt.date.fromisoformat(alerted[k])).days < 7
    return [k for k in out if not recent(k)], fails14


def main(probes=PROBES, send=None, state_path=STATE):
    today = dt.datetime.now(KST).date().isoformat()
    try:
        st = json.load(open(state_path, encoding="utf-8"))
    except (OSError, ValueError):
        st = {}
    sh = st.setdefault("source_health", {})
    lines, alerts = [], []
    for name, fn in probes:
        try:
            ok = fn()
        except Exception as e:      # 불러오다 오류 = 실패
            print(f"[source] {name} 오류 {type(e).__name__}: {str(e)[:80]}")
            ok = False
        if ok is None:
            lines.append(f"{name} -(키 없음)")
            continue
        rec = sh.setdefault(name, {"hist": [], "alerted": {}})
        rec["hist"] = [h for h in rec["hist"] if h[0] != today][-30:] + [[today, bool(ok)]]
        kinds, f14 = judge(rec["hist"], today, rec["alerted"])
        lines.append(f"{name} {'✅' if ok else '❌'}" + (f"(2주 실패 {f14})" if f14 else ""))
        for k in kinds:
            rec["alerted"][k] = today
            alerts.append((name, k, f14))
    st["source_health"] = sh
    open(state_path, "w", encoding="utf-8").write(json.dumps(st, ensure_ascii=False, indent=1) + "\n")
    print("📊 자료원 건강: " + " / ".join(lines))
    if alerts:
        msg = ["⚠️ 자료원 점검(12-12 기준)"]
        for name, k, f14 in alerts:
            msg.append(f"- {name}: 3번 연속 실패 → 직접 만든 도구로 바꾸기 시작(회장)" if k == "3연속"
                       else f"- {name}: 최근 2주 {f14}번 실패 - 알려 드림(바꾸기 조건은 아님)")
        text = "\n".join(msg)
        print(text)
        if send is None:
            try:
                import blog_engine as be
                send = be._telegram_send_message
            except Exception:
                send = None
        if send:
            send(text)
        summ = os.environ.get("GITHUB_STEP_SUMMARY")
        if summ and any(k == "3연속" for _, k, _ in alerts):
            bad = ", ".join(n for n, k, _ in alerts if k == "3연속")
            open(summ, "a", encoding="utf-8").write(f"❌ 자료원 3번 연속 실패: {bad} - 직접 만든 도구로 바꾸기\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
