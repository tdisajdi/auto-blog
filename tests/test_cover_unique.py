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
    monkeypatch.setenv("ONDO_NO_ART_FETCH", "1")   # 시험은 박물관에 가지 않음
    picks = json.load(open(tmp_path / "picks.json", encoding="utf-8"))
    n = sum(len(v) for v in picks.values())
    got = [cover.pick_art("usa", f"글 {i}")["file"] for i in range(n)]
    assert len(set(got)) == n                       # 미국 풀이 다 쓰여도 다른 나라 풀에서 겹치지 않게
    assert cover.pick_art("usa", "글 0")["file"] == got[0]   # 같은 열쇠는 늘 같은 그림
    assert cover.pick_art("usa", "새 글") is None   # 다 쓰이면 겹치지 않고 멈춤
    assert cover.country_for("SK하이닉스는 어떤 회사인가") == "korea"


def test_auto_find_used_when_country_empty(tmp_path, monkeypatch):
    """12-01 T12: 그 나라 빈 그림이 없으면 새로 찾은 그림(같은 나라)을 다른 나라 그림보다 먼저 씀."""
    from ondo.media import cover, art_auto
    json.dump({"usa": [{"file": "usa/a.jpg"}], "japan": [{"file": "japan/b.jpg"}]}, open(tmp_path / "picks.json", "w"))
    json.dump({"옛 글": "usa/a.jpg"}, open(tmp_path / "assigned.json", "w"))
    monkeypatch.setattr(cover, "ART_DIR", str(tmp_path))
    def fake(country, log=None):
        p = json.load(open(tmp_path / "picks.json"))
        new = {"file": f"{country}/new.jpg", "auto": True}
        p[country].append(new); json.dump(p, open(tmp_path / "picks.json", "w"))
        return new
    monkeypatch.setattr(art_auto, "find", fake)
    assert cover.pick_art("usa", "새 글")["file"] == "usa/new.jpg"


def test_auto_filters_and_describe():
    from ondo.media import art_auto
    assert art_auto.BAN.search("Bathers at Asnieres") and art_auto.BAN.search("The Battle of Trafalgar")
    assert not art_auto.BAN.search("The Annunciation") and not art_auto.BAN.search("Water Lilies")   # 종교 그림은 허용
    d = art_auto.describe({"src": "cma", "artist": "Claude Monet (French, 1840-1926)", "title": "Water Lilies",
                           "date": "1915", "license": "CC0 (Cleveland Museum of Art)"})
    assert d["credit"] == "Claude Monet, Water Lilies (1915) · CC0"
    assert "클리블랜드 미술관" in d["about"]["ko"] and "Monet" in d["about"]["en"]


def test_best_square_picks_colorful_side():
    from PIL import Image, ImageDraw
    from ondo.media import art_auto
    import random
    random.seed(1)
    im = Image.new("RGB", (300, 100), "white")
    d = ImageDraw.Draw(im)
    for _ in range(400):   # 오른쪽 1/3만 여러 색 조각(그림), 왼쪽은 빈 종이
        x, y = random.randrange(200, 295), random.randrange(0, 95)
        d.rectangle([x, y, x + 5, y + 5], fill=tuple(random.randrange(256) for _ in range(3)))
    assert art_auto.best_square(im)[0] > 0.6
