"""필수 질문에 없는 세금·계좌 섹션을 기획에서 거름(12-02 846·1136)."""
from ondo.writing.desk import _stray_tax_heading


def test_stray_tax_heading():
    plan = {"sections": [{"heading": "일본 지수 두 개의 차이"}, {"heading": "어떤 계좌로 사고 세금은 어떻게?"}]}
    assert _stray_tax_heading(plan, ["두 지수 차이는?"]) == "어떤 계좌로 사고 세금은 어떻게?"
    assert _stray_tax_heading(plan, ["ISA 계좌로 살 수 있나?"]) is None
    assert _stray_tax_heading({"sections": [{"heading": "낙폭"}]}, []) is None
