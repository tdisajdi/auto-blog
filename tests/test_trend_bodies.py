"""12-02 1152: 트렌드 후보는 기사 본문을 2개 이상 읽어야 씀(관심도+제목만이면 건너뜀)."""
import topic_engine as te


def test_skip_without_bodies(monkeypatch):
    import trend_engine
    monkeypatch.setattr(trend_engine, "get_trending_searches", lambda geo: ["임금피크제"])
    monkeypatch.setattr(trend_engine, "get_interest", lambda *a, **k: {"임금피크제": {"momentum_pct": 300, "series": [1] * 12}})
    monkeypatch.setattr(te, "_ask_json", lambda *a, **k: {"picks": [{"keyword": "임금피크제", "why": "x"}]})
    monkeypatch.setattr(te, "google_news", lambda kw, n: [{"title": f"t{i}", "source": "s", "url": f"https://a/{i}"} for i in range(6)])
    monkeypatch.setattr(te, "trend_interest_block", lambda kw, i: "[관심도]\n")
    monkeypatch.setattr(te, "_trend_bodies", lambda kw: [])
    assert te.discover_trend() == []
    monkeypatch.setattr(te, "_trend_bodies", lambda kw: [("연합", "본문 " * 100), ("KBS", "본문")])
    got = te.discover_trend()
    assert len(got) == 1 and "[기사 본문 발췌" in got[0]["facts_text"]
