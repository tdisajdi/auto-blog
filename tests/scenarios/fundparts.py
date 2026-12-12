"""12-12: 크롬 긁기 대신 브라우저 없이 받는 ETF 구성종목·보수(_naver_etf_basic·_yf_fund_parts) - 진짜 망 없이 가짜 응답."""
import sys,os; os.chdir(sys.argv[1]); sys.path.insert(0, sys.argv[1])
from unittest import mock
import pandas as pd
from ondo.etf import universe as u


class R:
    def __init__(self, data, code=200):
        self.status_code, self._d = code, data

    def json(self):
        return self._d


def test_naver_basic_domestic_and_global():
    d = {"stockName": "KODEX 200", "constituentList": [
        {"itemCode": "005930", "itemName": "삼성전자", "constituentWeight": 31.27},
        {"reutersCode": "AAPL.O", "itemName": "애플", "constituentWeight": 8.21},
        {"reutersCode": "PG", "itemName": "P&G", "constituentWeight": "4.7"},
        {"itemName": "현금", "constituentWeight": None}]}
    with mock.patch.object(u.requests, "get", return_value=R(d)):
        name, h = u._naver_etf_basic("069500.KS")
    assert name == "KODEX 200"
    assert [x["symbol"] for x in h] == ["005930", "AAPL", "PG"]
    assert h[0]["weight"] == 31.27 and h[2]["weight"] == 4.7


def test_naver_basic_fail_is_empty():
    with mock.patch.object(u.requests, "get", return_value=R({}, 500)):
        assert u._naver_etf_basic("069500") == ("", [])
    with mock.patch.object(u.requests, "get", side_effect=OSError("x")):
        assert u._naver_etf_basic("069500") == ("", [])


def test_yf_fund_parts():
    fd = mock.Mock()
    fd.fund_operations = pd.DataFrame({"SPY": [0.000945]}, index=["Annual Report Expense Ratio"])
    fd.top_holdings = pd.DataFrame({"Name": ["Apple Inc", "NVIDIA"], "Holding Percent": [0.071, 0.065]},
                                   index=pd.Index(["AAPL", "NVDA"], name="Symbol"))
    with mock.patch.object(u.yf, "Ticker", return_value=mock.Mock(funds_data=fd)):
        er, h = u._yf_fund_parts("SPY")
    assert abs(er - 0.0945) < 1e-9
    assert h[0] == {"symbol": "AAPL", "name": "Apple Inc", "weight": 7.1}
    with mock.patch.object(u.yf, "Ticker", side_effect=RuntimeError):
        assert u._yf_fund_parts("SPY") == (None, [])


def test_no_browser_left():
    from ondo.etf import data
    assert data._create_chrome_driver() is None
    src = open(data.__file__, encoding="utf-8").read()
    assert "driver.get(" not in src and "find_element" not in src

test_naver_basic_domestic_and_global()
test_naver_basic_fail_is_empty()
test_yf_fund_parts()
test_no_browser_left()
print("fundparts ok")
# 12-12 주간 점검의 ETF 빈 칸 검사
import etf_auto as ea
from ondo.checks import weekly
ea.get_etf_real_data = lambda t, d, m: {"name": "KODEX 200", "expense_ratio": "0.15%", "top_holdings": [{}] * 10} if t.endswith(".KS") else {"name": "SPY", "expense_ratio": "N/A", "top_holdings": []}
r = weekly.check_etf_fields()
assert r[0] == "ETF 069500.KS ✅" and "보수·보유 종목" in r[1] and "❌" in r[1], r
print("fundparts weekly ok")
