"""12-08 854: 다시 쓰기 대상을 ?p=번호로 주면 '함께 보면 좋은 글'이 자기 글을 추천하던 것(2번째)."""
import topic_engine


def test_link_candidates_skip_self_by_id(monkeypatch):
    posts = [{"title": "테슬라 매출·낙폭, 그리고 ETF로 사면 담기는 비중", "link": "https://ondo99.com/2026/11/29/tesla/", "date": "2026-11-29", "id": 854},
             {"title": "MDD로 보는 ETF 위험", "link": "https://ondo99.com/2026/11/20/mdd/", "date": "2026-11-20", "id": 756}]
    monkeypatch.setattr(topic_engine, "get_wordpress_recent_posts", lambda *a, **k: posts, raising=False)
    monkeypatch.setenv("REPLACE_URL", "https://ondo99.com/?p=854")
    ids = [p["id"] for p in topic_engine._link_candidates("테슬라 영업이익률 17%대에서 5%대로 줄어든 동안 주가는?")]
    assert ids == [756]
