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
    # 12-25 1727: 한국 테마 ETF 글이 미국 그림으로 감
    assert cover.country_for("원자력 ETF 4종, 두산에너빌리티 주식보다 덜 떨어졌을까?") == "korea"
    assert cover.country_for("원자력 ETF 비교", ["KODEX원자력SMR"]) == "korea"
    assert cover.country_for("생산적금융 ISA에 국내 주식 ETF를 담으면, 세금이 얼마나 줄까?") == "korea"   # 1-02 1903: 후지산이 배정됨
    assert cover.country_for("IVV, TIGER 미국S&P500 비교") == "usa"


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


def test_find_uses_stored_candidates_first(tmp_path, monkeypatch):
    """12-01 첫 판 버그: 받아 둔 후보를 '이미 가진 것'으로 건너뛰어 미국 0장 → 후보부터, 네트워크 없이."""
    from PIL import Image
    from ondo.media import art_auto
    (tmp_path / "usa").mkdir()
    im = Image.new("RGB", (120, 80))
    for x in range(120):
        for y in range(80):
            im.putpixel((x, y), ((x * 7) % 256, (y * 11) % 256, ((x + y) * 5) % 256))
    im.save(tmp_path / "usa" / "cma-1.jpg")
    json.dump({"usa": [{"src": "cma", "id": 1, "title": "Autumn Hills", "artist": "A (American, 1800-1880)", "date": "1870",
                        "license": "CC0 (Cleveland Museum of Art)", "score": 1.2, "file": "usa/cma-1.jpg"},
                       {"src": "cma", "id": 2, "title": "Bathers", "score": 2.0, "file": "usa/cma-1.jpg"}]},
              open(tmp_path / "index.json", "w"))
    json.dump({"usa": []}, open(tmp_path / "picks.json", "w"))
    monkeypatch.setattr(art_auto, "POOL", str(tmp_path))
    monkeypatch.delenv("ONDO_NO_ART_FETCH", raising=False)
    monkeypatch.setattr(art_auto, "_candidates", lambda *a, **k: (_ for _ in ()).throw(AssertionError("네트워크로 감")))
    p = art_auto.find("usa")
    assert p["file"] == "usa/cma-1.jpg" and p["auto"] and "Autumn Hills" in p["credit"]


def test_same_painting_other_scan_is_caught(monkeypatch):
    """12-30: 신윤복 무녀신무가 스캔만 다른 두 파일로 1801·1834 표지에 둘 다 배정됨."""
    from PIL import Image
    from ondo.media import art_auto
    P = os.path.join(ROOT, "lab/art/pool")
    monkeypatch.setattr(art_auto, "POOL", P)   # 앞 시험이 cover로 임시 폴더를 넣어 둠
    im = Image.open(os.path.join(P, "korea/commons-24936597.jpg"))
    assert art_auto.same_art(im, {"korea": [{"file": "korea/commons-2799961.jpg"}]}) == "korea/commons-2799961.jpg"
    assert art_auto.same_art(im, {"korea": [{"file": "korea/commons-61100755.jpg"}]}) is None


def test_describe_drops_wiki_markup():
    from ondo.media import art_auto
    d = art_auto.describe({"src": "commons", "artist": "anonymous", "title": "Scholar's Books (image 1 of 3)", "date": "19th centurydate QS:P571,+1850", "license": "public domain"})
    assert d["credit"] == "작자 미상, Scholar's Books (19th century) · Public domain" and "QS" not in str(d)


def test_file_name_is_not_a_title():
    """27-01-02 1903: 사진 파일 이름·촬영 시각이 작품 이름·제작 연도로 표지에 나가지 않게."""
    from ondo.media.art_auto import describe, file_title
    assert file_title("BN-UV163 KOREAN 750RV 20170825120825") and file_title("IMG_2031") and file_title("DSC01234")
    assert not file_title("Scholar's Books and Objects (Chaekkeori)") and not file_title("책거리 병풍") and not file_title("View in 1867")
    d = describe({"title": "책거리", "artist": "Unknown", "date": "2016-04-27 11:33:03", "license": "public domain", "src": "commons"})
    assert "2016" not in d["credit"] + d["about"]["ko"]
