// 첫 화면 자료 도구 묶음에 쓰는 값 - 12-23 화면에서 그대로 옮김(실제 적용 땐 data_hub refresh가 매일 채움, 3일 넘거나 실패하면 숫자만 감춤)
window.HD={
 ko:{title:'직접 재는 숫자',tag:'DATA · 9 PAGES',all:'자료 9개 모두 보기',allUrl:'/data/',
  big:[
   {tag:'HEAT',name:'시장 체온계',q:'코스피·S&P 500은 지금 과열일까, 얼어붙었을까?',url:'/market-heat-index/',date:'12-22 종가',
    chips:[['코스피',16,'꽁꽁'],['S&P 500',25,'쌀쌀']]},
   {tag:'BOARD',name:'온도판',q:'환율·금리·금은 지난 1년 범위 중 어디쯤인가?',url:'/ondo-board/',date:'12-23 아침',
    bars:[['원/달러','1,337.3원',11],['미국 10년물','5.011%',78],['금','3,621달러',6]]},
   {tag:'TIMELINE',name:'증시 폭락·급등 연표',q:'큰 폭락 뒤 되찾는 데 얼마나 걸렸나?',url:'/market-events-timeline/',date:'12-22 종가',
    dd:[['코스피','−42.7%','6-22 고점 대비'],['S&P 500','−6.0%','10-06 고점 대비']]}],
  rows:[
   {name:'증시 폭락·급등 연표',q:'큰 폭락 뒤 되찾는 데 얼마나 걸렸나',url:'/market-events-timeline/',num:'코스피 고점 대비 −42.7%',mOnly:1},
   {name:'같은 지수 ETF 비교표',q:'보수·괴리율·거래대금을 한 표로',links:[['S&P500','/sp500-etf-compare/'],['나스닥100','/nasdaq100-etf-compare/'],['배당다우존스','/us-dividend-dowjones-etf-compare/'],['코스피200','/kospi200-etf-compare/']],num:'S&P500 총보수 연 0.005~0.07%'},
   {name:'대형주 실적·PER 비교표',q:'미국·한국 대형주를 같은 기준으로',url:'/large-cap-ratio-table/',num:''},
   {name:'G20 국가부채 순위',q:'나라 빚은 GDP의 몇 %인가',url:'/g20-fiscal-temperature/',num:'한국 34° 서늘함 (2025년)'},
   {name:'세계 주식시장 지도',q:'나라별 시가총액과 투자하는 길',url:'/world-stock-markets/',num:'미국 몫 49%'},
   {name:'세금·계좌 숫자',q:'양도세 공제·ISA 한도를 법령 원문으로',url:'/tax-account-numbers/',num:'11-22 원문 확인'}],
  strip:[['코스피 체온','16°',16],['S&P 500 체온','25°',25],['원/달러','1,337.3',11],['미국 10년물','5.011%',78],['코스피 고점 대비','−42.7%',-1]],stripLabel:'오늘의 숫자'},
 en:{title:'Numbers we measure',tag:'DATA',all:'Open the board',allUrl:'/en/ondo-board-en/',
  big:[{tag:'BOARD',name:'ONDO Board',q:'Where do the exchange rate, rates and gold sit in their 1-year range?',url:'/en/ondo-board-en/',date:'Dec 23 morning',
    bars:[['USD/KRW','1,337.3',11],['US 10Y','5.011%',78],['Gold','$3,621',6]]}],
  rows:[],strip:[['USD/KRW','1,337.3',11],['US 10Y','5.011%',78],['VIX','17.35',17],['Gold','$3,621',6]],stripLabel:'Today'}
};
