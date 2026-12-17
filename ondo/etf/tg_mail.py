"""텔레그램 ↔ 회장(Claude) 우편함 (12-17 사용자 '클로드·깃허브·텔레그램이 따로 논다').

클로드 세션은 텔레그램 주소에 못 닿고(이 환경 차단), 텔레그램도 클로드를 바로 깨우지 못한다.
그래서 저장소 파일 두 개를 우편함으로 두고 깃허브 10분 tick이 배달한다.
  lab/tg_inbox.json   텔레그램 → 회장: 승인·메모·종목 답장이 아닌 사용자 글. 회장이 깨어나면(아침 계획·안전망) 먼저 읽고 handled 표시.
  lab/tg_outbox.json  회장 → 텔레그램: 회장이 items에 {"text"}를 더해 main에 합치면 다음 tick이 보내고 sent 표시.
  하루 한 번(한국 22시 tick) 요약: 깃허브 운영 감시·오늘 바뀐 것(CHANGELOG ■)·안 읽은 우편·예약 공개.

  python -m ondo.etf.tg_mail          보낼 편지 배달 + (때가 되면) 하루 요약
"""
import datetime as dt
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
INBOX = os.path.join(ROOT, "lab", "tg_inbox.json")
OUTBOX = os.path.join(ROOT, "lab", "tg_outbox.json")
DIGEST_HOUR_UTC = 13          # 한국 22시
KEEP = 60                     # 오래된 편지는 이만큼만 남김(파일이 끝없이 커지지 않게)


def _load(p, default):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return default


def _save(p, d):
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def _now():
    return dt.datetime.now(dt.timezone.utc)


def save_inbox(text, msg_id=None, now=None):
    """승인·메모·종목 답장이 아닌 사용자 글을 회장 몫으로 남김."""
    now = now or _now()
    box = _load(INBOX, {"items": []})
    box.setdefault("items", []).append({"at": now.strftime("%Y-%m-%dT%H:%MZ"), "msg_id": msg_id,
                                        "text": text[:3000], "handled": False})
    box["items"] = [i for i in box["items"] if not i.get("handled")] + \
                   [i for i in box["items"] if i.get("handled")][-KEEP:]
    _save(INBOX, box)


def unread():
    return [i for i in _load(INBOX, {"items": []}).get("items", []) if not i.get("handled")]


def deliver(send, now=None):
    """보낼 편지(sent 없음)를 보내고 표시. 보낸 수를 돌려줌."""
    now = now or _now()
    box = _load(OUTBOX, {"items": []})
    n = 0
    for it in box.get("items", []):
        if it.get("sent") or not (it.get("text") or "").strip():
            continue
        if send("🤖 회장\n" + it["text"].strip()) is False:
            break
        it["sent"] = now.strftime("%Y-%m-%dT%H:%MZ")
        n += 1
    if n:
        box["items"] = [i for i in box["items"] if not i.get("sent")] + \
                       [i for i in box["items"] if i.get("sent")][-KEEP:]
        _save(OUTBOX, box)
    return n


def _today_changes(day):
    """CHANGELOG 맨 위 오늘 날짜 칸의 ■ 제목들."""
    try:
        text = open(os.path.join(ROOT, "CHANGELOG.txt"), encoding="utf-8").read(60000)
    except Exception:
        return []
    m = re.search(rf"^{day}\s*$(.*?)(?=^\d{{4}}-\d\d-\d\d\s*$)", text, flags=re.M | re.S)
    if not m:
        return []
    heads = [h.strip() for h in re.findall(r"^■\s*(.+)$", m.group(1), flags=re.M)]
    return list(dict.fromkeys(heads))


def digest_text(now=None):
    now = now or _now()
    kst = now + dt.timedelta(hours=9)
    lines = [f"📋 오늘 운영 요약 ({kst:%m-%d})"]
    st = _load(os.path.join(ROOT, "lab", "ops_status.json"), {})
    if st:
        lines.append("깃허브 감시: " + ("이상 없음" if st.get("ok") else f"{len(st.get('issues', []))}건 - " + "; ".join(st.get("issues", [])[:3])))
    ch = _today_changes(f"{kst:%Y-%m-%d}")
    if ch:
        lines.append("오늘 바뀐 것: " + " · ".join(ch[:8]))
    sch = _load(os.path.join(ROOT, "lab", "publish_schedule.json"), {}).get("items", [])
    todo = [i for i in sch if not i.get("done") and i.get("at")]
    if todo:
        lines.append("공개 예약: " + ", ".join(f"{i.get('id')}({i['at'][5:16].replace('T', ' ')}Z)" for i in todo[:4]))
    u = unread()
    if u:
        lines.append(f"회장이 아직 안 읽은 텔레그램 {len(u)}통")
    sent = [i for i in _load(OUTBOX, {"items": []}).get("items", []) if (i.get("sent") or "")[:10] == f"{now:%Y-%m-%d}"]
    if sent:
        lines.append(f"오늘 회장 보고 {len(sent)}통 보냄")
    return "\n".join(lines)


def maybe_digest(send, now=None):
    """한국 22시 tick에 하루 한 번."""
    now = now or _now()
    box = _load(OUTBOX, {"items": []})
    day = f"{now:%Y-%m-%d}"
    if now.hour != DIGEST_HOUR_UTC or box.get("digest") == day:
        return False
    if send(digest_text(now)) is False:
        return False
    box["digest"] = day
    _save(OUTBOX, box)
    return True


def main():
    import blog_engine as be

    def send(t):
        try:
            return be._telegram_send_message(t) is not False
        except Exception as e:
            print("텔레그램 보내기 실패:", type(e).__name__)
            return False
    n = deliver(send)
    d = maybe_digest(send)
    print(f"[우편함] 보냄 {n}통{' · 하루 요약 보냄' if d else ''} · 회장 안 읽음 {len(unread())}통")


if __name__ == "__main__":
    main()
