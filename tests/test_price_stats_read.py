"""12-02 1140: 3개월 -3%·한 달 -22%처럼 어긋나면 '한 달 전 가격은 3개월 전보다 +N%' 읽을 점을 준다. 평균 대비 방향도 분명히."""
import ast, os
import pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _pick(name):
    src = open(os.path.join(ROOT, "topic_engine.py"), encoding="utf-8").read()
    node = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == name)
    ns = {}
    exec(compile(ast.Module([node], []), "topic_engine.py", "exec"), ns)
    return ns[name]


def test_read_point():
    f = _pick("_price_stats")
    v = [90.0] * 190 + [90 + i * 0.6 for i in range(42)] + [115 - i * 1.2 for i in range(21)]   # 두 달 오르고 한 달 내림
    out = f(pd.Series(v, index=pd.date_range("2025-01-01", periods=len(v), freq="B")))
    assert "읽을 점: 한 달 전 가격은 3개월 전보다 +" in out and "올랐다가" in out and "지금 가격이 1년 평균" in out
