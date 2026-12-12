"""12-12 'ONDO 시장 체온' 계산 (사용자 '스스로 제한하지 말고 스페셜하고 전문적인 것, 블로그 콘셉트에 맞게').
지수 하나의 '체온'(0~100°) = 성격이 다른 6가지 관측값을 각각 '지난 10년 중 몇 번째(백분위)'로 바꿔 평균.
  추세(200일선과의 거리) · 모멘텀(60거래일 수익) · 밴드 위치(볼린저 %B) · RSI(14) · 고점 거리(52주 최고 대비) · 잔잔함(20일 변동성, 낮을수록 뜨거움)
뜨거울수록 '최근 10년에 비해 많이·꾸준히·조용히 올라 있다', 차가울수록 '많이·거칠게 내려 있다'. 예측·권유 아님(DECISIONS 11-11).
각 날의 백분위는 그날까지의 자료만 씀(미래 엿보기 없음)."""
import numpy as np

WIN, MIN = 2520, 756
PARTS = [("trend", "추세", "Trend"), ("mom", "모멘텀", "Momentum"), ("band", "밴드 위치", "Band"),
         ("rsi", "RSI", "RSI"), ("high", "고점 거리", "From high"), ("calm", "잔잔함", "Calm")]


def raw(c):
    c = np.asarray(c, float)
    n = len(c)
    s = lambda k: np.convolve(c, np.ones(k) / k, "valid")
    out = {k: np.full(n, np.nan) for k, _, _ in PARTS}
    out["trend"][199:] = c[199:] / s(200) - 1
    out["mom"][60:] = c[60:] / c[:-60] - 1
    m20 = s(20)
    sd = np.array([c[i - 19:i + 1].std() for i in range(19, n)])
    out["band"][19:] = np.where(sd > 0, (c[19:] - (m20 - 2 * sd)) / (4 * sd + 1e-12), .5)
    ch = np.diff(c)
    up, dn = np.maximum(ch, 0), np.maximum(-ch, 0)
    au, ad = up[:14].mean(), dn[:14].mean()
    for i in range(14, n):
        if i > 14:
            au = (au * 13 + up[i - 1]) / 14
            ad = (ad * 13 + dn[i - 1]) / 14
        out["rsi"][i] = 100 if ad == 0 else 100 - 100 / (1 + au / ad)
    hi = np.array([c[max(0, i - 251):i + 1].max() for i in range(n)])
    out["high"][251:] = (c / hi - 1)[251:]
    lr = np.diff(np.log(c))
    out["calm"][20:] = -np.array([lr[i - 20:i].std() for i in range(20, n)])
    return out


def temps(c):
    """→ (체온 배열, {부분: 백분위 배열}) 앞부분(자료 3년 미만)은 nan."""
    r = raw(c)
    n = len(c)
    pct = {}
    for k, _, _ in PARTS:
        v, p = r[k], np.full(n, np.nan)
        for i in range(n):
            if np.isnan(v[i]):
                continue
            w = v[max(0, i - WIN):i + 1]
            w = w[~np.isnan(w)]
            if len(w) >= MIN:
                p[i] = (w < v[i]).mean() * 100 + (w == v[i]).mean() * 50
        pct[k] = p
    return np.vstack([pct[k] for k, _, _ in PARTS]).mean(axis=0), pct     # 하나라도 nan이면 nan
