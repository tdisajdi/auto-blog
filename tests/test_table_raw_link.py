"""12-08 852: 계좌 규칙 표의 근거 조문 링크가 escape돼 코드 글자로 공개됨 → 링크는 링크로."""
import guide_calcs


def test_accounts_table_links_not_escaped():
    _, table = guide_calcs.render_accounts()
    assert "&lt;a" not in table and '<a href="https://' in table
