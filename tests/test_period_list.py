"""12-08 870: 분기·기간 숫자 <li> 목록은 막는 지적(C7 2편 연속)."""
from ondo.checks import lint

Q = "<ul><li>2025년 7~9월: 매출 24.4조 원</li><li>2025년 10~12월: 매출 32.8조 원</li><li>2026년 1~3월: 매출 52.6조 원</li></ul>"
P = "<ul><li>1년: 테슬라 -9.7% / SPY +7.5%</li><li>3년: 테슬라 +74.3%</li><li>5년: 테슬라 +22.1%</li></ul>"
OK = "<ul><li>운용보수가 낮음</li><li>배당이 분기마다 나옴</li><li>3년 이상 보유하면 세금 차이</li></ul>"


def _hit(h):
    _, issues, _f = lint.fix_and_check("<h1>t</h1><p>본문</p>" + h)
    return [i for i in issues if i.startswith("분기·기간 숫자 목록")]


def test_quarter_and_period_lists_blocked():
    assert _hit(Q) and _hit(P)
    assert all(not i.startswith(lint.SOFT) for i in _hit(Q))


def test_plain_list_ok():
    assert not _hit(OK)
