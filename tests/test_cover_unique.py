"""12-01 표지 그림 중복: 한 그림은 한 글만(영어판은 원글 제목을 열쇠로 써서 같은 그림 - 여기선 열쇠 하나)."""
import json, os, shutil, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def test_assigned_has_no_duplicates():
    a = json.load(open(os.path.join(ROOT, "lab/art/pool/assigned.json"), encoding="utf-8"))
    vals = list(a.values())
    assert len(vals) == len(set(vals)), [v for v in set(vals) if vals.count(v) > 1]


def test_pick_art_never_reuses(tmp_path, monkeypatch):
    from ondo.media import cover
    src = os.path.join(ROOT, "lab/art/pool")
    shutil.copy(os.path.join(src, "picks.json"), tmp_path / "picks.json")
    json.dump({}, open(tmp_path / "assigned.json", "w"))
    monkeypatch.setattr(cover, "ART_DIR", str(tmp_path))
    picks = json.load(open(tmp_path / "picks.json", encoding="utf-8"))
    n = sum(len(v) for v in picks.values())
    got = [cover.pick_art("usa", f"글 {i}")["file"] for i in range(n)]
    assert len(set(got)) == n                       # 미국 풀이 다 쓰여도 다른 나라 풀에서 겹치지 않게
    assert cover.pick_art("usa", "글 0")["file"] == got[0]   # 같은 열쇠는 늘 같은 그림
    assert cover.pick_art("usa", "새 글") is None   # 다 쓰이면 겹치지 않고 멈춤
    assert cover.country_for("SK하이닉스는 어떤 회사인가") == "korea"
