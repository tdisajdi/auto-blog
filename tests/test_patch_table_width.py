"""12-27: 고침으로 넣는 표가 휴대폰에서 잘리면 넣기 전에 멈춤(705·873·1739에서 세 번 되풀이)."""
from site_pages.patch_post import apply, table_px


def _t(rows):
    return "<table>" + "".join("<tr>" + "".join(f"<{'th' if i == 0 else 'td'}>{c}</{'th' if i == 0 else 'td'}>" for c in r) + "</tr>" for i, r in enumerate(rows)) + "</table>"


WIDE = _t([["해", "KODEX 골드선물(H)", "ACE KRX금현물", "GLD(원화)", "GLD(달러)"], ["올해", "가", "나", "다", "라"]])
OK = _t([["미국(달러)", "총보수", "수익률", "금액"], ["VOO", "가", "나", "다"]])


def test_wide_table_blocked():
    assert table_px(WIDE) > 415 > table_px(OK)
    _, p = apply("<p>앞 문단</p>", [{"old": "앞 문단", "new": "앞 문단" + WIDE}])
    assert p and "휴대폰" in p[0]
    c, p = apply("<p>앞 문단</p>", [{"old": "앞 문단", "new": OK}])
    assert not p and OK in c


def test_fact_number_before_comma_is_known():
    """12-29 771: 자료의 '28.7,'·'485.4.'가 새 숫자로 잡혀 멈춤 → 문장부호를 떼고 대조. 자료에 없는 숫자는 그대로 막음."""
    from site_pages import patch_post as m
    p = [{"old": "가", "new": "가 28.7만 원, 485.4만 원"}]
    assert m.apply("<p>가</p>", p, "해마다: 2017 28.7, 합계 485.4.")[1] == []
    assert m.apply("<p>가</p>", p, "해마다: 2017 28.7,")[1]
