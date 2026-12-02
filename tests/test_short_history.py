"""12-02 1136: 상장 1년 미만 ETF는 연평균(CAGR)·5년 시뮬레이션을 내지 않는다."""
import ast, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _pick(path, name):
    src = open(os.path.join(ROOT, path), encoding="utf-8").read()
    node = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == name)
    ns = {}
    exec(compile(ast.Module([node], []), path, "exec"), ns)
    return ns[name]


def test_short_history():
    f = _pick("ondo/writing/analysis.py", "short_history")
    assert f({"cagr_years": 0.6}) and not f({"cagr_years": 1.2}) and not f({})


def test_scenario_box_skips_young_etf():
    src = open(os.path.join(ROOT, "ondo/etf/visuals.py"), encoding="utf-8").read()
    assert "상장한 지 1년이 되지 않아 5년 보유 시뮬레이션을 계산하지 않았습니다" in src
