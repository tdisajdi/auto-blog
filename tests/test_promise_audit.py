import json
from datetime import datetime, timezone

from site_pages.promise_audit import audit


def test_audit(tmp_path):
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
    rows = [{"type": "user", "timestamp": now, "message": {"content": "브렌트유도 해 줘"}},
            {"type": "assistant", "timestamp": now, "message": {"content": [{"type": "text", "text": "알겠습니다.\n내일 아침에 맡기겠습니다."}]}},
            {"type": "user", "timestamp": now, "message": {"content": "<task-notification>x"}}]
    p = tmp_path / "s.jsonl"
    p.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows), encoding="utf-8")
    got = audit(str(p), 1)
    assert len(got) == 1 and got[0][1] == ["내일 아침에 맡기겠습니다."]
