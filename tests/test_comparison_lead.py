"""12-08 1247: 비교 자료에 머리 숫자·판단 기준 줄(판단 기준은 도입 숫자 대신 두 차이만). 쌍둥이 상품엔 안 붙음."""
import numpy as np
import pandas as pd
from ondo.writing import analysis as an


def _s(end, dip, seed):
    idx = pd.bdate_range("2024-12-03", periods=500)
    s = pd.Series(np.linspace(100, end, 500), idx)
    s.iloc[300:350] *= dip
    return s


def test_lead_and_judgment_lines():
    blk = an.same_period_block(["A", "B"], {"A": _s(208, 0.6, 1), "B": _s(253, 0.58, 2)})
    lead = next(l for l in blk.split("\n") if l.startswith("[이 비교의 답"))
    judge = next(l for l in blk.split("\n") if "[판단 기준" in l)
    assert "+108.0%" in lead and "+153.0%" in lead
    assert "45.0%p 덜 올랐고" in judge and "2.0%p 작았음" in judge and "+108.0%" not in judge


def test_twin_has_no_judgment():
    a = _s(208, 0.6, 1)
    blk = an.same_period_block(["A", "B"], {"A": a, "B": a * 1.0001})
    assert an.is_twin(blk) and "판단 기준" not in blk and "이 비교의 답" not in blk
