import datetime as dt
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ondo.etf import tg_mail as tm  # noqa: E402


def test_mailbox(tmp_path, monkeypatch):
    monkeypatch.setattr(tm, "INBOX", str(tmp_path / "in.json"))
    monkeypatch.setattr(tm, "OUTBOX", str(tmp_path / "out.json"))
    tm.save_inbox("이거 봐줘", 5)
    assert len(tm.unread()) == 1
    json.dump({"items": [{"text": "보고1"}, {"text": "보고2", "sent": "x"}]}, open(tm.OUTBOX, "w"))
    got = []
    assert tm.deliver(lambda t: got.append(t) or True) == 1 and got == ["🤖 회장\n보고1"]
    assert tm.deliver(lambda t: got.append(t) or True) == 0           # 두 번 보내지 않음
    json.dump({"items": [{"text": "실패"}]}, open(tm.OUTBOX, "w"))
    assert tm.deliver(lambda t: False) == 0 and not json.load(open(tm.OUTBOX))["items"][0].get("sent")
    t13 = dt.datetime(2026, 12, 17, 13, 3, tzinfo=dt.timezone.utc)
    assert not tm.maybe_digest(lambda t: True, t13.replace(hour=12))
    sent = []
    assert tm.maybe_digest(lambda t: sent.append(t) or True, t13)
    assert not tm.maybe_digest(lambda t: True, t13.replace(minute=13))  # 하루 한 번
    assert "오늘 운영 요약" in sent[0] and "안 읽은 텔레그램 1통" in sent[0]
