"""12-21 다른 분야는 ETF 데이터 글로: 분야별 주제가 따로 잡히고, 섹터 ETF가 대표지수 쌍둥이로 섞이지 않는지.
설정 검사(.env)를 거치는 모듈이라 import 대신 필요한 정의만 떼어 본다."""
import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _assign(path, name):
    tree = ast.parse((ROOT / path).read_text(encoding="utf-8"))
    for n in tree.body:
        if isinstance(n, ast.Assign) and any(getattr(t, "id", "") == name for t in n.targets):
            return ast.literal_eval(n.value)
    raise KeyError(name)


def _cls(name):
    rules = _assign("ondo/etf/universe.py", "_KR_UNDERLYING_RULES")
    return next(((th, g) for pat, g, th in rules if re.search(pat, name, flags=re.I)), None)


def test_kr_sector_names():
    assert _cls("KODEX 미국S&P500헬스케어") == ("바이오·헬스케어", "헬스케어")
    assert _cls("KODEX 바이오")[0] == "바이오·헬스케어"
    assert _cls("TIGER 미국필라델피아반도체나스닥")[0] == "기술·반도체"
    assert _cls("ACE 원자력테마딥서치")[0] == "에너지"
    assert _cls("TIGER 미국S&P500") == ("미국 대표지수", "S&P500")


def test_us_sector_themes():
    u = _assign("ondo/etf/config.py", "ETF_UNIVERSE")
    assert u["XBI"]["theme"] == "바이오·헬스케어" and u["SOXX"]["theme"] == "기술·반도체" and u["URA"]["theme"] == "에너지"
    assert u["ICLN"]["region"] == "GL"
    sel = (ROOT / "ondo/etf/selection.py").read_text(encoding="utf-8")
    assert '"바이오·헬스케어"' in sel and 'm.get("region")' in sel


def test_recommendation_shows_question_not_pitch():
    """12-24 사용자 지적: 추천 '이유'(매력적인 투자 기회 등)가 실제 글과 다름 → 글이 답할 질문을 보이고, 없으면 이유로."""
    src = (ROOT / "ondo/etf/approval.py").read_text(encoding="utf-8")
    fn = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "_why_line")
    ns = {}
    exec(compile(ast.Module([fn], []), "approval", "exec"), ns)
    assert ns["_why_line"]({"question": "5년 낙폭은?", "reason": "투자 기회"}) == "이 글이 답할 질문: 5년 낙폭은?"
    assert ns["_why_line"]({"question": None, "reason": "신호 1위"}) == "이유: 신호 1위"
    assert src.count("{_why_line(") == 2
