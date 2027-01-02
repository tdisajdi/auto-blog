"""표지 그림을 '글마다 그때' 박물관에서 찾기(2026-12-01 사용자: '포스팅 때마다 중복 없이 찾으면 안 돼?' - BACKLOG T12).

골라 둔 그림(picks.json)에 그 나라 빈 그림이 없을 때 cover.pick_art가 부른다.
  - 출처: 시카고·클리블랜드·메트 미술관(CC0), 위키미디어 공용(퍼블릭 도메인·공공누리 1유형) - site_pages/art_pool.py의 검색을 다시 씀
  - 거르기: 작가 사후 70년(사망 1955년 이하, 모르면 1900년 이전 작품), 흑백·여백 많은 그림(채도), 노출·폭력 낱말.
    종교 그림은 거르지 않음(12-01 사용자 '여러 종교 다 올리면 상관없음').
  - 이미 쓴 작품·거절한 작품(rejected.json)과 겹치지 않음
  - 자르기: 색이 가장 꽉 찬 정사각 자리를 코드가 고름
  - 설명: 박물관 정보(작가·작품명·연도·소장처)만으로 틀에 맞춤 - 그림 내용은 지어내지 않음
  - picks.json에 'auto': true로 남김 → 공개 전 회장이 표지 한 장을 봄(이상하면 reject → 다시 찾기)

  python -m ondo.media.art_auto reject usa/cma-123.jpg   그 그림을 거절(배정 풀고 다시 안 씀)
  python -m ondo.media.art_auto stats                      자동 찾기·거절 수(주간 성적표 한 줄)
"""
import io
import json
import os
import random
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
POOL = os.path.join(ROOT, "lab", "art", "pool")

# 노출·폭력만 거름(종교 허용). 작품명 기준이라 놓치는 것은 회장이 표지 한 장 보기로 잡는다.
BAN = re.compile(r"\b(nude|nudes|naked|nudity|bather|bathers|bathing|odalisque|venus|leda|susanna|"
                 r"battle|war|warrior|massacre|martyr|martyrdom|execution|executed|murder|slaughter|decapitat\w*|"
                 r"behead\w*|severed|corpse|dead|death|dying|suicide|torture|wounded|blood|killing|combat|fight\w*|"
                 r"dano\w*|portraits?|"   # 12-23: 단오풍정(목욕 장면) 두 장이 후보에 있었음, 초상은 정사각으로 자르면 머리가 잘림(소년 초상 12-13·스님 12-23)
                 r"boxing|boxer\w*|prize ?fight\w*|stag at sharkey\w*)\b", re.I)
MIN_SCORE = 0.7          # art_pool.score 점수(채도/60 + 꽉 참). 12-01: 사람이 고른 그림 최저 0.75 → 0.9는 너무 높아 미국 새 그림 0장
MAX_DOWNLOADS = 14       # 한 번 찾을 때 받아 볼 그림 수 한도(시간·예의)
TIME_LIMIT = 120         # 초


def _load(name, default):
    try:
        return json.load(open(os.path.join(POOL, name), encoding="utf-8"))
    except Exception:
        return default


def _save(name, data):
    json.dump(data, open(os.path.join(POOL, name), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def used_keys():
    """이미 가진 그림(모든 나라 파일)·거절한 그림의 '출처-번호' - 다시 받지 않는다."""
    keys = set()
    for c in os.listdir(POOL):
        d = os.path.join(POOL, c)
        if os.path.isdir(d):
            keys |= {os.path.splitext(f)[0] for f in os.listdir(d)}
    keys |= {os.path.splitext(os.path.basename(f))[0] for f in _load("rejected.json", [])}
    return keys


def dhash(im):
    im = im.convert("L").resize((9, 8))
    return [im.getpixel((c, r)) > im.getpixel((c + 1, r)) for r in range(8) for c in range(8)]


def same_art(im, picks, limit=10):
    """이미 표지로 고른 그림과 같은 작품(다른 스캔·다른 파일 번호)인가 → 그 파일. 12-30: 무녀신무 스캔 두 장이 1801·1834에, 76323881·169545도 같은 그림."""
    from PIL import Image
    h = dhash(im)
    for a in (x for v in picks.values() for x in v):
        f = os.path.join(POOL, a["file"])
        if os.path.exists(f) and sum(x != y for x, y in zip(h, dhash(Image.open(f)))) <= limit:
            return a["file"]
    return None


def best_square(im, steps=9):
    """긴 쪽을 따라 정사각 창을 밀며 색이 가장 꽉 찬 자리 → [x0, y0, x1, y1] (0~1 비율)."""
    from site_pages.art_pool import score
    w, h = im.size
    side = min(w, h)
    best, box = -1, (0, 0, side, side)
    for i in range(steps):
        x = round((w - side) * i / max(1, steps - 1))
        y = round((h - side) * i / max(1, steps - 1))
        b = (x, y, x + side, y + side)
        s = score(im.crop(b))[0]
        if s > best:
            best, box = s, b
    return [round(box[0] / w, 3), round(box[1] / h, 3), round(box[2] / w, 3), round(box[3] / h, 3)]


def _clean_artist(a):
    a = re.sub(r"\s*\(.*?\)", "", str(a or "")).split("\n")[0].strip(" ,")
    return "작자 미상" if not a or re.match(r"(anonymous|unknown)\b", a, re.I) else a


def file_title(title):
    """작품 이름이 아니라 사진 파일 이름인가(27-01-02 1903: 'BN-UV163 KOREAN 750RV 20170825120825'가 표지 설명에 나감)."""
    return bool(re.search(r"\d{8,}|^(IMG|DSC[NF]?|PXL|P\d{6,}|scan)[-_ ]?\d+|\.(jpe?g|tiff?|png)$", str(title or "").strip(), re.I))


def describe(c):
    """박물관 정보만으로 credit·about(지어낸 묘사 없음)."""
    artist = _clean_artist(c.get("artist"))
    artist_en = "an unknown artist" if artist == "작자 미상" else artist   # 12-23: 영어 설명에 '작자 미상'이 섞였음
    title = re.sub(r"\s+", " ", str(c.get("title") or "Untitled")).strip()[:90]
    title = re.sub(r"\s*\(image \d+ of \d+\)", "", title)
    # 12-30 1834: 위키미디어 날짜에 기계용 꼬리표('19th centurydate QS:P571,+1850')가 섞여 표지 설명에 나감
    date = re.sub(r"\s+", " ", re.sub(r"date QS:.*", "", str(c.get("date") or ""))).strip()[:30]
    if re.match(r"(before|after|by)\b", date, re.I):   # 박물관 정리 연도('before 1956' = 소장 등록)라 제작 연도로 오해됨 → 뺌
        date = ""
    if re.search(r"\d\d:\d\d", date):   # 시:분이 있으면 그린 날이 아니라 사진 찍은 때
        date = ""
    lic = str(c.get("license") or "")
    short = "CC0" if "cc0" in lic.lower() else ("공공누리 제1유형" if "kogl" in lic.lower() or "공공누리" in lic else "Public domain")
    where = {"aic": ("시카고 미술관", "the Art Institute of Chicago"), "cma": ("클리블랜드 미술관", "the Cleveland Museum of Art"),
             "met": ("메트로폴리탄 미술관", "the Metropolitan Museum of Art"),
             "commons": ("위키미디어 공용", "Wikimedia Commons")}.get(c.get("src"), ("", ""))
    when = f"({date})" if date else ""
    return {
        "credit": f"{artist}, {title} {when} · {short}".replace("  ", " "),
        "about": {"ko": f"{artist}의 작품 「{title}」{when}. {where[0]} 소장 자료." if where[0] != "위키미디어 공용"
                  else f"{artist}의 작품 「{title}」{when}. 위키미디어 공용 자료.",
                  "en": f"“{title}” {when} by {artist_en}. From {where[1]}.".replace("  ", " ")},
    }


def _candidates(country, log):
    """그 나라 검색어·분류를 섞은 순서로 하나씩 내놓음(한 번에 다 받지 않음)."""
    from site_pages import art_pool as ap
    jobs = [("aic", q) for q in ap.QUERIES.get(country, [])] + [("cma", q) for q in ap.QUERIES.get(country, [])] + \
           [("met", q) for q in ap.QUERIES.get(country, [])[:4]] + [("commons", c) for c in ap.COMMONS.get(country, [])]
    random.shuffle(jobs)
    for src, q in jobs:
        try:
            got = {"aic": ap.from_aic, "cma": ap.from_cma, "commons": ap.from_commons}[src](country, q, log) if src != "met" \
                else ap.from_met(country, q, log, cap=8)
        except Exception as e:
            log.append(f"{src} '{q}' 실패: {type(e).__name__}")
            continue
        random.shuffle(got)
        yield from got


def _from_pool(country, log):
    """12-01: 11-21에 받아 둔 후보(index.json, 이미 CC0·사후 70년 거름) 중 아직 picks에 없는 것부터 - 네트워크 없이.
    첫 판은 이 후보를 '이미 가진 것'으로 보고 건너뛰어, 점수 낮은 새 검색 결과만 보다가 미국 0장이었음."""
    from PIL import Image
    idx = _load("index.json", {}).get(country) or []
    picks = _load("picks.json", {})
    have = {a["file"] for v in picks.values() for a in v} | set(_load("rejected.json", []))
    for c in sorted(idx, key=lambda x: -(x.get("score") or 0)):
        f = c.get("file")
        if not f or f in have or (c.get("score") or 0) < MIN_SCORE or not os.path.exists(os.path.join(POOL, f)):
            continue
        if file_title(c.get("title")) or BAN.search(f"{c.get('title', '')} {c.get('artist_display', '')}"):
            log.append(f"거름(낱말) {f}")
            continue
        im = Image.open(os.path.join(POOL, f)).convert("RGB")
        if same_art(im, picks):
            log.append(f"같은작품 {f} = {same_art(im, picks)}")
            continue
        pick = {"file": f, "crop": best_square(im), "url": c.get("url"), "license": c.get("license"),
                "auto": True, "score": c.get("score"), **describe(c)}
        picks.setdefault(country, []).append(pick)
        _save("picks.json", picks)
        print(f"🖼 표지 그림(받아 둔 후보에서): {f} - {pick['credit']}")
        return pick
    return None


def find(country, log=None):
    """그 나라 새 그림 하나를 받아 picks.json에 넣고 그 항목을 돌려줌. 못 찾으면 None(그때는 다른 나라 그림으로)."""
    if os.environ.get("ONDO_NO_ART_FETCH"):
        return None
    from PIL import Image
    from site_pages import art_pool as ap
    log = log if log is not None else []
    if country not in ap.QUERIES:
        return None
    got = _from_pool(country, log)
    if got:
        return got
    start, tries, seen = time.time(), 0, used_keys()
    for c in _candidates(country, log):
        if tries >= MAX_DOWNLOADS or time.time() - start > TIME_LIMIT:
            break
        key = f"{c['src']}-{c['id']}"
        if key in seen or file_title(c.get("title")) or BAN.search(f"{c.get('title', '')} {c.get('artist_display', '')}"):
            continue
        seen.add(key)
        tries += 1
        r = ap.get(c["img"], timeout=30)
        if not r:
            continue
        try:
            im = Image.open(io.BytesIO(r.content)).convert("RGB")
        except Exception:
            continue
        s, color, full = ap.score(im)
        if color < ap.MIN_COLOR or s < MIN_SCORE:
            log.append(f"점수 미달 {key} {s}")
            continue
        if same_art(im, _load("picks.json", {})):
            log.append(f"같은작품 {key}")
            continue
        im.thumbnail((640, 640))
        os.makedirs(os.path.join(POOL, country), exist_ok=True)
        rel = f"{country}/{key}.jpg"
        im.save(os.path.join(POOL, rel), quality=90)
        pick = {"file": rel, "crop": best_square(im), "url": c.get("url"), "license": c.get("license"),
                "auto": True, "score": s, **describe(c)}
        picks = _load("picks.json", {})
        picks.setdefault(country, []).append(pick)
        _save("picks.json", picks)
        log.append(f"새 그림 {rel} (점수 {s})")
        print(f"🖼 표지 그림 새로 찾음: {rel} - {pick['credit']}")
        return pick
    why = {}
    for l in log:
        why[l.split(" ")[0]] = why.get(l.split(" ")[0], 0) + 1
    print(f"⚠️ {country} 새 그림 못 찾음({tries}장 봄, {why}) - 다른 나라 그림으로")
    return None


def reject(rel):
    """회장이 본 표지가 이상하면: 그 그림을 picks에서 빼고 배정을 풀고 rejected.json에 남김(다시 안 받음)."""
    # 12-17: 'lab/art/pool/usa/x.jpg'처럼 저장소 경로로 주면 기록('usa/x.jpg')과 안 맞아 배정이 안 풀림(117843·144732 두 번) - 앞 경로를 뗌
    rel = rel.replace("\\", "/").split("lab/art/pool/")[-1].lstrip("./")
    picks = _load("picks.json", {})
    for c in picks:
        picks[c] = [a for a in picks[c] if a["file"] != rel]
    _save("picks.json", picks)
    assigned = _load("assigned.json", {})
    freed = [k for k, v in assigned.items() if v == rel]
    for k in freed:
        del assigned[k]
    _save("assigned.json", assigned)
    rej = _load("rejected.json", [])
    if rel not in rej:
        rej.append(rel)
    _save("rejected.json", rej)
    print(f"거절: {rel} (배정 풀린 글: {', '.join(freed) or '없음'}) - 그 글은 cover:글번호로 다시 만들면 새 그림")
    return freed


def stats():
    """표지 자동 찾기 효과 - 주간 성적표 한 줄. 12-03: '남은 수'는 QA가 '그림 바닥'으로 오해(글마다 박물관에서 새로 찾으므로 부족 없음)."""
    picks = _load("picks.json", {})
    auto = sum(bool(a.get("auto")) for lst in picks.values() for a in lst)
    return (f"표지: 글마다 박물관에서 자동으로 찾음(부족 없음) - 지금까지 자동 {auto}장 · 거절 {len(_load('rejected.json', []))}장"
            " (거절이 늘면 검색·거르기 손볼 신호)")


if __name__ == "__main__":
    sys.path.insert(0, ROOT)
    if len(sys.argv) > 2 and sys.argv[1] == "reject":
        reject(sys.argv[2])
    elif len(sys.argv) > 1 and sys.argv[1] == "find":
        print(find(sys.argv[2] if len(sys.argv) > 2 else "usa"))
    else:
        print(stats())
