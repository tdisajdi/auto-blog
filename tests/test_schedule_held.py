"""12-04: 854·870·881이 11-29~12-01 공개됐는데 '보류' 목록·상태 문서엔 그대로 남아 회장이 보류로 믿음(사용자 '너가 하는데 틀릴 수 있어?').
공개(또는 예약)된 글이 보류 목록에 남아 있으면 시험이 막는다."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_held_not_published_or_scheduled():
    d = json.loads((ROOT / "lab/publish_schedule.json").read_text(encoding="utf-8"))
    ko = {i["id"] for i in d["items"] if i.get("kind") == "ko"}
    held = set((d.get("held") or {}).get("ids") or [])
    assert not (held & ko), f"보류 목록에 공개·예약된 글이 있음: {sorted(held & ko)} - held.ids에서 빼고 PROJECT_STATUS 보류 줄도 고칠 것"
