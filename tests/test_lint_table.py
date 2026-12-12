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
    # 12-02 846: 기준 문장을 다른 꼴로 고쳐 쓴 것은 남은 것으로 봄
    assert judgment_lost(before, "<p>수익률을 다시 비교할 때는 환율이 얼마나 움직였는지도 같이 보면, 차이를 읽을 수 있습니다.</p>") == []


def test_table_reread_in_list_and_split_sentences():
    """12-02 T17: 목록으로 옮긴 표 칸, 문장마다 2개씩 나눠 읽은 문단도 잡는다(1129). 해석 문단(표 숫자 1개)은 안 잡음."""
    from ondo.checks.lint import table_rereads
    tab = "<table><tr><td>-3.5%</td><td>-6.4%</td><td>-2.9%</td><td>-14.5%</td><td>+7.1%</td><td>-3.0%</td><td>-14.8%</td><td>-22.9%</td></tr></table>"
    li = tab + "<ul><li>SPY: 3개월 달러 -3.5% → 원화 -6.4%</li><li>6개월 달러 -2.9% → 원화 -14.5%</li></ul>"
    assert any("목록으로" in x for x in table_rereads(li, [tab]))
    split = tab + "<p>QQQ는 달러 기준 +7.1%였지만 원화로는 -3.0%였습니다. GLD는 달러 -14.8%, 원화 -22.9%였습니다.</p>"
    assert any("나눠" in x for x in table_rereads(split, [tab]))
    ok = tab + "<p>손실의 대부분은 환율에서 나왔습니다. 6개월 원화 -14.5% 중 주가 몫은 작았습니다.</p>"
    assert table_rereads(ok, [tab]) == []


def test_unlinked_refs_skips_linked():
    """12-02 846: 링크 바로 뒤 '글에 정리'는 링크 있는 언급(오탐이었음), 링크 없는 언급은 그대로 잡음."""
    from ondo.checks import crosspost as c
    h = '<p>세금 차이는 <a href="x">세금 비교</a> 글에 정리되어 있습니다.</p><p>자세한 건 세금 비교 글에서 확인하세요.</p>'
    got = c.unlinked_refs(1, h)
    assert len(got) == 1 and "자세한" in got[0][2]


def test_direct_vs_etf_soft():
    """12-02 832: 직접 vs ETF 고르기 문장은 [참고]로 고쳐쓰기에 전달(막지는 않음)."""
    from ondo.checks import lint
    _, issues, _ = lint.fix_and_check("<h1>엔비디아</h1><p>직접 투자와 ETF 중 어느 방식이 맞는지 종합적으로 고려해야 합니다.</p>")
    assert any("직접 투자 vs ETF" in i and i.startswith(lint.SOFT) for i in issues)
    _, issues, _ = lint.fix_and_check("<h1>엔비디아</h1><p>SPY에 100만 원을 넣으면 약 7만 원이 엔비디아 몫입니다.</p>")
    assert not any("직접 투자 vs ETF" in i for i in issues)


def test_news_number_claims_1363():
    """12-12: 뉴스 링크 문장에 기사 제목에 없는 숫자(1325·1363 오인용 2번째)."""
    from ondo.checks import lint
    facts = ("- 공포 속 개인 매수 늘어 - 한국경제 (한국경제) https://n.example/a1\n"
             "- S&P 500 ETF inflows stay strong - Benzinga (Benzinga) https://n.example/b2\n")
    bad = ('<p>VIX 20~30 구간에서 3개월 뒤 가장 나빴던 경우는 -17.3%였다는 점은 '
           '<a href="https://n.example/a1">한국경제</a> 보도와 같은 흐름입니다.</p>')
    good = ('<p><a href="https://n.example/b2">Benzinga</a>는 시장 불안에도 S&amp;P 500 지수 ETF로 자금 유입이 강하다고 전했습니다.</p>'
            '<p>같은 구간 3개월 뒤 가장 나빴던 경우는 -17.3%였습니다.</p>')
    got = lint.news_number_claims(bad, facts)
    assert len(got) == 1 and "-17.3" in got[0] and not got[0].startswith(lint.SOFT)
    assert lint.news_number_claims(good, facts) == []
    assert lint.news_number_claims(bad, "") == []
