"""12-02 846 2차: 기획 다시 받기는 버린 이유를 다음 요청에 알려 주고, 끝까지 걸리면 뉴스용 기본 설계 대신 그 섹션만 뺀 마지막 기획을 쓴다."""
import json
from types import SimpleNamespace
from ondo.writing import desk


class _Log:
    def __init__(self):
        self.steps = []

    def step(self, name, **kw):
        self.steps.append((name, kw))


def test_redo_note_and_fallback(monkeypatch):
    sent = []
    secs = [{"heading": "엔화와 원화 수익", "goal": "g 판단 기준", "chars": 1200},
            {"heading": "지수 차이", "goal": "g", "chars": 1200},
            {"heading": "낙폭", "goal": "g", "chars": 1200},
            {"heading": "어떤 계좌로 살까", "goal": "g", "chars": 1000}]
    reply = json.dumps({"title": "t", "sections": secs})

    def fake_call(text, **kw):
        sent.append(text)
        return SimpleNamespace(text=reply, model="fake")
    monkeypatch.setattr(desk.llm, "call", fake_call)
    log = _Log()
    plan = desk.make_plan("기초 가이드", "seed", "facts", "", log, must=["q"])
    assert len(sent) == len(desk.ANGLES)
    assert "앞 설계를 버린 이유" not in sent[0] and "앞 설계를 버린 이유" in sent[1] and "어떤 계좌로 살까" in sent[1]
    assert [s["heading"] for s in plan["sections"]] == ["엔화와 원화 수익", "지수 차이", "낙폭"]   # 기본 설계가 아님


def test_tax_guide_keeps_tax_section(monkeypatch):
    """1-02 1903: 제목이 세금·계좌인 가이드는 세금 섹션 때문에 기획을 버리지 않는다."""
    secs = [{"heading": h, "goal": "g 판단 기준", "chars": 1200} for h in ("두 계좌의 차이", "세금은 얼마나 줄까", "담을 수 없는 것")]
    monkeypatch.setattr(desk.llm, "call", lambda text, **kw: SimpleNamespace(text=json.dumps({"title": "t", "sections": secs}), model="fake"))
    why = lambda seed: [kw.get("reason", "") for n, kw in run(seed).steps if "다시" in n]

    def run(seed):
        log = _Log()
        desk.make_plan("기초 가이드", seed, "facts", "", log, must=["q"])
        return log
    assert any("세금·계좌 섹션" in x for x in why("엔화와 일본 ETF"))
    assert not any("세금·계좌 섹션" in x for x in why("생산적금융 ISA에 담으면 세금이 얼마나 줄까"))
