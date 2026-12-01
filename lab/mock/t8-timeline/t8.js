// T8 연표 시안 - 화면에 끼우는 조각(적용 때는 페이지 HTML + 깃허브 실행이 만든 지수 JSON으로)
(()=>{
const en = location.pathname.startsWith('/en');
const E = window.T8_EVENTS;
const T = en ? {h1:'Market events timeline', lede:'Big market events since 1985 on one long index chart. Tap a number to read what happened.',
  idx:['S&P 500','Nikkei 225','KOSPI','DAX'], per:['All','20Y','10Y','5Y'], scale:['Log','Linear'], up:'Rally', down:'Fall',
  why:'Why', what:'What', mkt:'Market', mktv:'S&P 500 peak to trough −○○% · back to the peak in ○ months', mktu:'S&P 500 low to high +○○% over ○ months', src:'Source', srcv:'one official body or news outlet per event', rel:'Related post', note:'Prices: Yahoo Finance, monthly close, price only (no dividends). Log scale shows a 10% move the same size at any level.'}
 : {h1:'세계 시장 큰 사건 연표', lede:'1985년부터 시장을 크게 움직인 사건을 지수 그래프 한 장에 모았습니다. 번호를 누르면 무슨 일이었는지 볼 수 있어요.',
  idx:['S&P 500','닛케이 225','코스피','DAX'], per:['전체','20년','10년','5년'], scale:['로그','보통'], up:'오른 사건', down:'내린 사건',
  why:'왜', what:'무슨 일', mkt:'시장', mktv:'S&P 500 고점→저점 −○○% · 고점 회복까지 ○개월', mktu:'S&P 500 저점→고점 +○○% · ○개월 동안', src:'출처', srcv:'사건마다 기관·언론 1개 이상', rel:'관련 글', note:'가격: Yahoo Finance 월말 종가, 배당 빼고 가격만. 로그 눈금은 어느 높이에서든 같은 10% 움직임을 같은 크기로 보여 줍니다.'};
const head = document.querySelector('.o-page-head h1, .o-page-head .wp-block-post-title'); if (head) head.textContent = T.h1;
const box = document.querySelector('.wp-block-post-content'); if (!box) return;
const seg = (name, arr, on) => '<div class="t8-seg" role="group" aria-label="'+name+'">' + arr.map((a,i)=>'<button type="button"'+(i===on?' aria-pressed="true"':'')+'>'+a+'</button>').join('') + '</div>';
box.innerHTML = '<div class="t8">' +
 '<p class="t8-lede">'+T.lede+'</p>' +
 '<div class="t8-ctrl">'+seg('index',T.idx,0)+seg('period',T.per,0)+seg('scale',T.scale,0)+'</div>' +
 '<div class="t8-chart"><span class="t8-tag">DATA</span><span class="t8-sample">SAMPLE</span><div id="t8-plot" class="ondo-chart"></div></div>' +
 '<p class="t8-key"><span class="is-up">'+T.up+'</span><span class="is-down">'+T.down+'</span><span class="t8-note">'+T.note+'</span></p>' +
 '<ol class="t8-list">' + E.map(e=>{const t=en?e.en:e.ko; return '<li id="t8-e'+e.n+'" class="'+(e.up?'is-up':'is-down')+'">' +
   '<div class="t8-when"><b>'+e.n+'</b><span>'+e.d.replace('-','.')+(e.end?' – '+e.end.replace('-','.'):'')+'</span></div>' +
   '<div class="t8-body"><h3>'+t[0]+'</h3><dl><dt>'+T.why+'</dt><dd>'+t[1]+'</dd><dt>'+T.what+'</dt><dd>'+t[2]+'</dd><dt>'+T.mkt+'</dt><dd class="t8-todo">'+(e.up?T.mktu:T.mktv)+'</dd></dl>' +
   '<p class="t8-src">'+T.src+': <span class="t8-todo">'+T.srcv+'</span>'+(e.n===9?' · <a href="'+(en?'/en/':'/2026/12/01/alphabet-company-overview-revenue-mdd-etf/')+'">'+T.rel+' →</a>':'')+'</p></div></li>';}).join('') + '</ol></div>';
// 시안용 모양 데이터(실제 값 아님): 대략의 꺾임만 이어 붙인 월별 선
const anchors = [['1985-01',170],['1987-08',330],['1987-11',230],['1990-06',360],['1990-10',300],['1995-01',460],['2000-03',1500],['2002-10',800],['2007-10',1550],['2009-03',700],['2015-05',2100],['2018-12',2500],['2020-02',3380],['2020-03',2580],['2021-12',4770],['2022-10',3580],['2024-12',5880],['2026-11',6800]];
const mon = s=>{const [y,m]=s.split('-').map(Number);return y*12+m-1;};
const xs=[],ys=[];let seed=7;const rnd=()=>{seed=(seed*16807)%2147483647;return seed/2147483647-.5;};
for(let k=0;k<anchors.length-1;k++){const [a,va]=anchors[k],[b,vb]=anchors[k+1];const A=mon(a),B=mon(b);
 for(let t=A;t<B;t++){const f=(t-A)/(B-A);xs.push(Math.floor(t/12)+'-'+String(t%12+1).padStart(2,'0')+'-01');ys.push(Math.exp(Math.log(va)+(Math.log(vb)-Math.log(va))*f)*(1+rnd()*.05));}}
const at = d=>{const i=xs.indexOf(d+'-01');return ys[i<0?ys.length-1:i];};
const RED='#ec4a37', BLUE='#3d6dff', INK='#18202c';
const shapes = E.filter(e=>e.end).map(e=>({type:'rect',xref:'x',yref:'paper',x0:e.d+'-01',x1:e.end+'-01',y0:0,y1:1,fillcolor:e.up?RED:BLUE,opacity:.08,line:{width:0},layer:'below'}));
const mob = innerWidth < 620;
const mk = up=>{const L=E.filter(e=>e.up===up);return {type:'scatter',mode:'markers+text',x:L.map(e=>e.d+'-01'),y:L.map(e=>at(e.d)*(up?0.72:1.38)),text:L.map(e=>String(e.n)),textfont:{color:'#fff',size:11,family:'Pretendard, sans-serif'},
  customdata:L.map(e=>e.n),hovertext:L.map(e=>(en?e.en:e.ko)[0]),hoverinfo:'text',marker:{size:mob?16:20,color:up?RED:BLUE,line:{color:INK,width:2},symbol:'square'},showlegend:false};};
Plotly.newPlot('t8-plot',[{type:'scatter',mode:'lines',x:xs,y:ys,line:{color:INK,width:1.6},hovertemplate:'%{x|%Y.%m}  %{y:,.0f}<extra></extra>',showlegend:false},mk(true),mk(false)],
 {height:mob?280:420,margin:{l:mob?40:52,r:12,t:36,b:36},paper_bgcolor:'#fffdf7',plot_bgcolor:'#fffdf7',shapes,
  xaxis:{showgrid:false,linecolor:INK,linewidth:2,tickformat:'%Y',dtick:mob?'M120':'M60',fixedrange:false},
  yaxis:{type:'log',tickvals:[100,200,500,1000,2000,5000,10000],gridcolor:'#e3dccb',griddash:'dot',tickformat:',.2~f',zeroline:false},
  font:{family:'Pretendard, sans-serif',color:'#5c6575',size:mob?11:12},hoverlabel:{bgcolor:INK,font:{color:'#fff'}}},
 {displayModeBar:false,responsive:true});
const pick = n=>{document.querySelectorAll('.t8-list li').forEach(li=>li.classList.toggle('is-on',li.id==='t8-e'+n));const li=document.getElementById('t8-e'+n);if(li)li.scrollIntoView({behavior:'smooth',block:'center'});};
document.getElementById('t8-plot').on('plotly_click',ev=>{const p=ev.points[0];if(p.customdata)pick(p.customdata);});
window.T8_PICK = pick;
})();
