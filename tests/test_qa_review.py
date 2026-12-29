"""12-03 주간 QA: 함정 섞기·인용 대조·O/X 함정 판정이 맞게 도는지(네트워크 없이)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site_pages"))
import qa_review as q


def test_canary_inserted_and_numbered():
    lines = [f"12-0{i % 3 + 1} 무엇: 변경 {i}번 내용입니다 / 왜: 시험" for i in range(20)]
    out, n = q.with_canary(lines, 49)
    assert len(out) == 21 and q.CANARIES[49 % len(q.CANARIES)] in out[n - 1]


def test_quote_check_and_caught():
    nb = ["12-01 무엇: 표지 그림을 박물관에서 자동으로 찾음 / 왜: 손이 덜 감", "12-02 무엇: " + q.CANARIES[0]]
    res = {"findings": [{"n": 2, "quote": "한국어 공개를 하루 5편으로 늘림", "verdict": "어긋남"},
                        {"n": 1, "quote": "표지를 사람이 직접 그림으로", "verdict": "근거 부족"}]}
    c = q.check(res, nb, 2, "audit")
    assert c["caught"] and c["invented"] == [1]


def test_ox_canary():
    nb = ["a 무엇: 하나", "b 무엇: 둘"]
    c = q.check({"items": [{"n": 1, "ox": "O"}, {"n": 2, "ox": "x"}]}, nb, 2, "ox")
    assert c["caught"] and c["missing"] == []


def test_inputs_not_empty():
    assert "목표" in q.goals_text() and q.changes(days=30)


def test_quote_with_line_number_prefix():
    """12-28: 인용 앞에 '2. '가 붙어도 원문이면 인정하고 함정도 잡은 것으로 센다."""
    import qa_review as q
    lines = ["12-22 무엇: 가나다라마바사 / 왜: 아자차카", "12-22 무엇: 영어판을 같은 분에 바로 공개 / 왜: 한 번에"]
    r = q.check({"findings": [{"n": 2, "quote": "2. 12-22 무엇: 영어판을 같은 분에 바로 공개"}, {"n": 1, "quote": "1. 없는 문장을 지어냄 지어냄"}]}, lines, 2, "audit")
    assert r["caught"] and r["invented"] == [1]
