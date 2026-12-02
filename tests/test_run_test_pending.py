"""12-02 낮 추천 주제(trend:임금피크제)를 시험 실행에 넣으면 새로 고르지 않고 그 추천을 그대로 쓴다."""
import json
import topic_engine as te


def test_pending_used(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / te.PENDING_TOPIC_FILE).write_text(json.dumps(
        {"category": "trend", "topic_key": "trend:임금피크제", "title_seed": "t", "facts_text": "[사실 자료]"}, ensure_ascii=False))
    ran = []
    monkeypatch.setattr(te, "run_confirmed", lambda: ran.append(1))
    monkeypatch.setitem(te.ADAPTERS, "trend", lambda: (_ for _ in ()).throw(AssertionError("새로 고르면 안 됨")))
    te.run_test("trend:임금피크제")
    assert ran == [1]
    got = json.loads((tmp_path / te.CONFIRMED_TOPIC_FILE).read_text())
    assert got["topic_key"] == "trend:임금피크제"


def test_other_key_falls_back(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("TEST_TICKER", "")   # run_test가 바꾸는 환경을 시험 뒤 되돌림(다른 시나리오에 새지 않게)
    (tmp_path / te.PENDING_TOPIC_FILE).write_text(json.dumps({"topic_key": "trend:다른것", "facts_text": "x"}))
    monkeypatch.setitem(te.ADAPTERS, "trend", lambda: [])
    monkeypatch.setattr(te, "run_confirmed", lambda: (_ for _ in ()).throw(AssertionError("안 돌아야 함")))
    te.run_test("trend:임금피크제")   # 후보 없음으로 끝남
