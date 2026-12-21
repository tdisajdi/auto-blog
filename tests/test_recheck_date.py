"""12-01: 다시 검증에 '자료 받은 날'을 붙여, 글의 'N월 N일 기준'을 지어낸 날짜로 잘못 판정하지 않게(854 치명 2건)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_with_data_date():
    from site_pages.fact_recheck import with_data_date
    assert with_data_date("자료", "2026-11-22T00:02:24").startswith("[자료 받은 날] 2026년 11월 22일")
    assert with_data_date("자료", "2026-11-21T16:30:00").startswith("[자료 받은 날] 2026년 11월 22일")   # UTC → 한국 날짜
    assert with_data_date("자료", None) == "자료"


def test_recheck_reads_patch_facts_too():
    """12-22 756: 실행 기록이 있어도 lab/patches/<번호>.facts.txt(보강 새 자료)를 함께 대조."""
    import pathlib
    src = (pathlib.Path(__file__).resolve().parent.parent / "site_pages" / "fact_recheck.py").read_text(encoding="utf-8")
    assert "f != alt and os.path.exists(alt)" in src
