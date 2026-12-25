"""국내 주식형 ETF를 해외 자산·해외지수 세금으로 쓰던 것(12-02 1136 반도체 ETF)."""
import ast
import types
from pathlib import Path

from ondo.writing.analysis import kr_equity_tax_free, ticker_facts

ROOT = Path(__file__).resolve().parent.parent


def _pick(path, names):
    """설정 검사(.env)를 거치는 모듈이라 import 대신 필요한 정의만 떼어 실행."""
    tree = ast.parse((ROOT / path).read_text(encoding="utf-8"))
    keep = [n for n in tree.body if (isinstance(n, ast.FunctionDef) and n.name in names)
            or (isinstance(n, ast.Assign) and any(getattr(t, "id", "") in names for t in n.targets))]
    ns = {}
    exec(compile(ast.Module(body=keep, type_ignores=[]), path, "exec"), ns)
    return types.SimpleNamespace(**ns)

EA = types.SimpleNamespace(_is_overseas_listed=lambda d: False, OVERSEAS_ACCOUNT_NOTE="x", TAX_US_DIVIDEND_WITHHOLDING=0.15,
                           TAX_DOMESTIC_DIVIDEND=0.154, OVERSEAS_CG_DEDUCTION=2_500_000, TAX_OVERSEAS_CAPITAL_GAINS=0.22,
                           ISA_TAX_FREE_LIMIT=2_000_000, ISA_SEPARATE_TAX=0.099)


def test_labels():
    _fx_exposure_label = _pick("ondo/etf/data.py", {"_FOREIGN_ASSET_WORDS", "_KR_INDEX_WORDS", "_fx_exposure_label"})._fx_exposure_label
    assert _fx_exposure_label(True, "KODEX AI반도체TOP2플러스", "FnGuide AI반도체 TOP2+ 지수").startswith("없음 (국내")
    assert _fx_exposure_label(True, "1Q K반도체TOP2+", "NICE K반도체 TOP2 MAX+ 지수").startswith("없음 (국내")
    assert _fx_exposure_label(True, "TIGER 미국S&P500", "S&P 500").startswith("있음 (국내 상장이지만")
    assert _fx_exposure_label(True, "TIGER 미국필라델피아반도체나스닥", None).startswith("있음")
    assert _fx_exposure_label(True, "어떤 ETF", None) == "확인 필요"


def test_tax_lines():
    dom = {"name": "KODEX AI반도체TOP2플러스", "index": "FnGuide AI반도체 TOP2+ 지수", "fx_exposure": "없음 (국내 상장, 국내 자산)",
           "listing": "국내 상장", "yield": "0.12%", "returns": {"1년": None, "1개월": -10.7}}
    t = ticker_facts("395160.KS", dom, EA, "12월 2일")
    assert "매매차익은 비과세" in t and "해외지수" not in t
    assert "+0.00%" not in t
    bond = dict(dom, name="KODEX 국고채3년", index="KIS 국고채 3년 지수")
    assert not kr_equity_tax_free(bond)
    unknown = dict(dom, fx_exposure="확인 필요")
    assert "매매차익" not in ticker_facts("1.KS", unknown, EA, "12월 2일")


def test_account_note_by_type():
    """12-25 1739: 선물형 ETF를 'IRP 가능'으로 줌."""
    from ondo.writing.analysis import kr_account_note as n
    assert "IRP(퇴직연금)에서는 살 수 없음" in n({"name": "KODEX 골드선물(H)"})
    assert "연금저축·IRP에서는 살 수 없음" in n({"name": "KODEX 200선물인버스2X"})
    assert n({"name": "ACE KRX금현물"}).endswith("IRP 계좌로도 살 수 있음")


def test_find_key():
    _find_key = _pick("ondo/etf/universe.py", {"_find_key"})._find_key
    assert _find_key({"a": [{"b": {"etfKeyIndicator": {"dividendYieldTtm": 0.57}}}]}, "etfKeyIndicator") == {"dividendYieldTtm": 0.57}
