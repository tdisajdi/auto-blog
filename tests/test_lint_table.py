"""12-01: 계산표 숫자를 문장으로 다시 읽기(R9) - 854·870에서 2번 → 교열 [참고] 지적으로 고쳐쓰기에 전달."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_table_rereads():
    from ondo.checks import lint
    vis = ["2022년 44.6조 원 6.8조 원 15.3% 2023년 32.8조 원 -7.7조 원 2025년 97.1조 원 47.2조 원 48.6%"]
    bad = "<p>매출은 2022년 44.6조 원에서 2023년 32.8조 원으로 줄었다가 2025년 97.1조 원이 되었습니다.</p>"
    ok = "<p>2023년에는 영업이익이 -7.7조 원으로 적자였습니다.</p>"
    got = lint.table_rereads(bad, vis)
    assert got and got[0].startswith(lint.SOFT) and lint.blocking(got) == []   # 막지는 않고 고쳐쓰기에 전달
    assert lint.table_rereads(ok, vis) == []
    assert lint.table_rereads(bad, []) == []


def test_patch_judgment_lost():
    from site_pages.patch_post import judgment_lost
    before = "<p>실적을 다시 볼 때는 영업이익률을 보면 됩니다.</p><p>끝.</p>"
    assert judgment_lost(before, "<p>끝.</p>")
    assert judgment_lost(before, before) == []
    assert judgment_lost("<p>끝.</p>", "<p>끝.</p>") == []
