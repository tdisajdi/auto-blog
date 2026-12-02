// T8 3판 시안(지수 버튼 하나로 그래프·사건 표 같이) - 화면에 끼우는 조각. 선·숫자는 모양 보기용 예시(SAMPLE), 적용 때 깃허브 실행이 만든 지수 JSON으로.
(()=>{
const en = location.pathname.startsWith('/en');
const E = window.T8_EVENTS;
const IDX = ['S&P 500', en?'Nikkei 225':'닛케이 225', en?'KOSPI':'코스피', 'DAX'];
const MO = en?'○ mo':'○개월';   // 2판은 영어판에도 '개월'이 나왔음(고침)
const IDX5 = IDX.concat(en?'All 4':'4개 모두');   // 지수 버튼(그래프·목록 위 같은 상태), 마지막 = 4개 모두
const START = ['1985-01','1985-01','1996-12','1988-01'];   // 예시: 지수별 자료 시작(적용 때 받은 값으로)
const T = en ? {h1:'Market events timeline', lede:'Big market events since 1985 on one long index chart, with how far each index fell and how long it took to come back.',
  now:'How far below the high, now', nowc:['Index','Latest','From the high','High on'], upd:'Updated daily · date ○○○○.○○.○○',
  unit:['Weekly','Monthly','Yearly'], per:['All','20Y','10Y','5Y'], scale:['Log','Linear'], ev:['All events','Rallies','Falls'], krw:'S&P 500 in won',
  up:'Rally', down:'Fall', why:'Why', what:'What', tcol:['Index','Peak to trough','Took','Back to the peak'], tcolu:['Index','Low to high','Took'], show:'Show on chart', src:'Source', srcv:'one official body or news outlet per event', rel:'Related post',
  note:'Prices: Yahoo Finance, price only (no dividends). Won line: S&P 500 × USD/KRW. Log scale shows a 10% move the same size at any level.',
  top:'Biggest one-day moves, top 10', topc:['Rank','Date','Fall','Date','Rise'], over:'Crises side by side', overl:'Day 0 = the peak before each fall. Lines show the % below that peak.', dec:s=>s+'s'}
 : {h1:'세계 시장 큰 사건 연표', lede:'1985년부터 시장을 크게 움직인 사건을 지수 그래프 한 장에 모았습니다. 지수마다 얼마나 떨어졌고, 되돌아오는 데 얼마나 걸렸는지도 같이 봅니다.',
  now:'지금 고점에서 몇 % 아래', nowc:['지수','지금','고점 대비','고점 날짜'], upd:'매일 갱신 · 기준일 ○○○○.○○.○○',
  unit:['주','월','년'], per:['전체','20년','10년','5년'], scale:['로그','보통'], ev:['전체 사건','오른 사건','내린 사건'], krw:'원화로 본 S&P 500',
  up:'오른 사건', down:'내린 사건', why:'왜', what:'무슨 일', tcol:['지수','고점→저점','걸린 기간','고점 회복까지'], tcolu:['지수','저점→고점','걸린 기간'], show:'그래프에서 보기', src:'출처', srcv:'사건마다 기관·언론 1개 이상', rel:'관련 글',
  note:'가격: Yahoo Finance, 배당 빼고 가격만. 원화 선 = S&P 500 × 원/달러 환율. 로그 눈금은 어느 높이에서든 같은 10% 움직임을 같은 크기로 보여 줍니다.',
  top:'하루 최대 하락일·상승일 TOP 10', topc:['순위','날짜','하락','날짜','상승'], over:'위기 겹쳐 보기', overl:'0일 = 하락 직전 고점. 선은 그 고점에서 몇 % 아래인지입니다.', dec:s=>s+'년대'};
const head = document.querySelector('.o-page-head h1, .o-page-head .wp-block-post-title'); if (head) head.textContent = T.h1;
const box = document.querySelector('.wp-block-post-content'); if (!box) return;
const seg = (k, arr, on) => '<div class="t8-seg" data-k="'+k+'" role="group">' + arr.map((a,i)=>'<button type="button" data-i="'+i+'"'+(i===on?' aria-pressed="true"':'')+'>'+a+'</button>').join('') + '</div>';
const dot = s=>s.replace('-','.');
const when = e=>dot(e.d)+(e.end===null?'':' – '+(e.end?dot(e.end):''));
const decades = [...new Set(E.map(e=>e.d.slice(0,3)+'0'))];
const tbl = e=>'<table class="t8-mini"><thead><tr>'+(e.up?T.tcolu:T.tcol).map(c=>'<th>'+c+'</th>').join('')+'</tr></thead><tbody>'+IDX.map((x,i)=>{
  const none = (i===2 && e.d<'1996') || (i===3 && e.d<'1988');   // 자료가 시작되기 전(시작 연도는 받을 때 확인)
  return '<tr data-i="'+i+'"><th>'+x+'</th>'+(none?'<td colspan="'+(e.up?2:3)+'" class="t8-none">'+(en?'no data yet':'이때 자료 없음')+'</td>':'<td>'+(e.up?'+○○%':'−○○%')+'</td><td>'+MO+'</td>'+(e.up?'':'<td>'+MO+'</td>'))+'</tr>';}).join('')+'</tbody></table>';
box.innerHTML = '<div class="t8">' +
 '<p class="t8-lede">'+T.lede+'</p>' +
 '<section class="t8-now"><h2>'+T.now+'</h2><table><thead><tr>'+T.nowc.map(c=>'<th>'+c+'</th>').join('')+'</tr></thead><tbody>'+
   IDX.map(x=>'<tr><th>'+x+'</th><td>○,○○○</td><td class="t8-dd"><span class="t8-ddbar"><i style="width:'+[6,14,31,22][IDX.indexOf(x)]+'%"></i></span>−○.○%</td><td>○○○○.○○.○○</td></tr>').join('')+
   '</tbody></table><p class="t8-upd">'+T.upd+'</p></section>' +
 '<div class="t8-ctrl"><div class="t8-row">'+seg('idx',IDX5,4)+'<label class="t8-krw" hidden><input type="checkbox" id="t8-krw"> '+T.krw+'</label></div>' +
   '<div class="t8-row">'+seg('unit',T.unit,1)+seg('per',T.per,0)+seg('scale',T.scale,0)+'</div><div class="t8-row">'+seg('ev',T.ev,0)+'</div></div>' +
 '<div class="t8-chart" id="t8-chartbox"><span class="t8-tag">DATA</span><span class="t8-sample">SAMPLE</span><div id="t8-plot" class="ondo-chart"></div></div>' +
 '<p class="t8-key"><span class="is-up">'+T.up+'</span><span class="is-down">'+T.down+'</span><span class="t8-note">'+T.note+'</span></p>' +
 '<div class="t8-stick"><div class="t8-idxrow"><span>'+(en?'Tables show':'표에 보일 지수')+'</span>'+seg('idx',IDX5,4)+'</div><nav class="t8-jump" aria-label="decades">'+decades.map(d=>'<a href="#t8-d'+d+'">'+T.dec(d)+'</a>').join('')+'<a href="#t8-top">TOP 10</a><a href="#t8-over">'+(en?'Side by side':'겹쳐 보기')+'</a></nav></div>' +
 decades.map(d=>'<h2 class="t8-dec" id="t8-d'+d+'">'+T.dec(d)+'</h2><ol class="t8-list">'+E.filter(e=>e.d.startsWith(d.slice(0,3))).map(e=>{const t=en?e.en:e.ko; return '<li id="t8-e'+e.n+'" class="'+(e.up?'is-up':'is-down')+'">' +
   '<div class="t8-when"><b>'+e.n+'</b><span>'+when(e)+'</span></div>' +
   '<div class="t8-body"><h3>'+t[0]+'</h3><dl><dt>'+T.why+'</dt><dd>'+t[1]+'</dd><dt>'+T.what+'</dt><dd>'+t[2]+'</dd></dl>' + tbl(e) +
   '<p class="t8-src"><button type="button" class="t8-show" data-n="'+e.n+'">'+T.show+' ↑</button>'+T.src+': <span class="t8-todo">'+T.srcv+'</span>'+(e.n===E.length?' · <a href="'+(en?'/en/':'/2026/12/01/alphabet-company-overview-revenue-mdd-etf/')+'">'+T.rel+' →</a>':'')+'</p></div></li>';}).join('')+'</ol>').join('') +
 '<section class="t8-more" id="t8-top"><h2>'+T.top+'</h2>'+seg('topidx',IDX,0)+'<div class="t8-scroll"><table class="t8-toptbl"><thead><tr>'+T.topc.map(c=>'<th>'+c+'</th>').join('')+'</tr></thead><tbody>'+
   Array.from({length:10},(_,i)=>'<tr><td>'+(i+1)+'</td><td>○○○○.○○.○○</td><td class="is-down">−○○.○%</td><td>○○○○.○○.○○</td><td class="is-up">+○○.○%</td></tr>').join('')+'</tbody></table></div></section>' +
 '<section class="t8-more" id="t8-over"><h2>'+T.over+'</h2><p class="t8-upd">'+T.overl+'</p><div class="t8-chart"><span class="t8-tag">DATA</span><span class="t8-sample">SAMPLE</span><div id="t8-over-plot" class="ondo-chart"></div></div></section>' +
 '</div>';

// ── 모양 보기용 예시 선(실제 값 아님) ──
const anchors=[['1985-01',170],['1987-08',330],['1987-11',230],['1990-06',360],['1990-10',300],['1995-01',460],['2000-03',1500],['2002-10',800],['2007-10',1550],['2009-03',700],['2011-04',1360],['2011-10',1130],['2015-05',2100],['2016-02',1860],['2018-09',2900],['2018-12',2500],['2020-02',3380],['2020-03',2580],['2021-12',4770],['2022-10',3580],['2024-12',5880],['2026-11',6800]];
const mon=s=>{const [y,m]=s.split('-').map(Number);return y*12+m-1;};
const ms=[],vs=[];let seed=7;const rnd=()=>{seed=(seed*16807)%2147483647;return seed/2147483647-.5;};
for(let k=0;k<anchors.length-1;k++){const [a,va]=anchors[k],[b,vb]=anchors[k+1];const A=mon(a),B=mon(b);for(let t=A;t<B;t++){const f=(t-A)/(B-A);ms.push(t);vs.push(Math.exp(Math.log(va)+(Math.log(vb)-Math.log(va))*f)*(1+rnd()*.05));}}
const fx = ms.map((t,i)=>900+300*Math.sin(i/40)+i*0.6);   // 예시 환율 모양
const iso=t=>Math.floor(t/12)+'-'+String(t%12+1).padStart(2,'0')+'-01';
const RED='#ec4a37',BLUE='#3d6dff',INK='#18202c',INK3='#5c6575';
const S={idx:4,unit:1,per:0,scale:0,ev:0,krw:false,hi:null};
// 지수별 예시 선: S&P 모양을 비틀어 만듦(실제 값 아님)
const wob=[[0,1,0],[.9,60,1.2],[.5,33,.6],[.35,47,.9]];
const lines=wob.map(([a,p,g],k)=>vs.map((v,i)=>v*Math.exp(a*Math.sin(i/p)+(k===1?-g*Math.max(0,(i-60)/500):0))));
const COL=['#18202c','#2bb3c0','#ff8a3d','#5c6575'], DASH=['solid','solid','solid','dash'];   // DAX는 점선(S&P 검정과 구분)
const mob=innerWidth<620;
const series=()=>{const step=[1,1,12][S.unit];const keep=[1e9,240,120,60][S.per];const last=ms[ms.length-1];
  const idx=ms.map((t,i)=>i).filter(i=>last-ms[i]<keep&&(ms[i]%step===0||step===1));return idx;};
const valAt=d=>{const i=ms.indexOf(mon(d));return vs[i<0?vs.length-1:i];};
function draw(){
  const ix=series(); const x=ix.map(i=>iso(ms[i])); const lastIso=iso(ms[ms.length-1]);
  const all=S.idx===4, one=all?null:S.idx, krw=S.krw&&S.idx===0;
  const span=e=>[mon(e.d)-18,Math.min(mon(e.end||lastIso.slice(0,7))+18,ms[ms.length-1])];
  const vis=S.hi?(()=>{const [a,b]=span(E.find(e=>e.n===S.hi));return ix.filter(i=>ms[i]>=a&&ms[i]<=b);})():ix;
  const norm=all||krw;   // 여러 선이면 단위가 달라 '시작 = 100'으로(LESSONS 12-01)
  const has=(k,i)=>ms[i]>=mon(START[k]);
  const ser=k=>{const v0=vis.find(i=>has(k,i)); return ix.map(i=>has(k,i)?(norm?lines[k][i]/lines[k][v0]*100:lines[k][i]):null);};
  const ks=all?[0,1,2,3]:[one]; const Y={}; ks.forEach(k=>Y[k]=ser(k));
  const hv='%{x|%Y.%m}  %{y:,.0f}<extra>%{fullData.name}</extra>';
  const tr=ks.map(k=>({type:'scatter',mode:'lines',x,y:Y[k],connectgaps:false,name:krw?(en?'S&P 500 in dollars':'달러로 본 S&P 500'):IDX[k],line:{color:all?COL[k]:INK,width:all&&k?1.5:1.8,dash:all?DASH[k]:'solid'},hovertemplate:hv}));
  if(krw){const v0=vis[0];tr.push({type:'scatter',mode:'lines',x,y:ix.map(i=>lines[0][i]*fx[i]/(lines[0][v0]*fx[v0])*100),name:T.krw,line:{color:RED,width:1.6,dash:'dot'},hovertemplate:hv});}
  const base=all?0:one;   // 번호 표식은 고른 지수 선(4개 모두면 S&P) 위·아래에
  const L=E.filter(e=>(S.ev===0||(S.ev===1)===e.up)&&e.d+'-01'>=x[0]&&e.d>=START[base]);   // 고른 지수 자료가 없던 때 사건은 번호를 안 찍음(목록엔 '이때 자료 없음')
  const yAt=d=>{const j=ix.indexOf(ms.indexOf(mon(d)));return Y[base][j<0?0:j]||Y[base].find(v=>v);};
  [true,false].forEach(up=>{const M=L.filter(e=>e.up===up);tr.push({type:'scatter',mode:'markers+text',x:M.map(e=>e.d+'-01'),y:M.map(e=>yAt(e.d)*(up?0.72:1.38)),text:M.map(e=>String(e.n)),
    textfont:{color:'#fff',size:mob?10:11},customdata:M.map(e=>e.n),hovertext:M.map(e=>(en?e.en:e.ko)[0]),hoverinfo:'text',marker:{size:mob?16:20,color:up?RED:BLUE,symbol:'square',line:{color:INK,width:2}},showlegend:false});});
  const shapes=L.filter(e=>e.end!==null).map(e=>({type:'rect',xref:'x',yref:'paper',x0:e.d+'-01',x1:(e.end||lastIso.slice(0,7))+'-01',y0:0,y1:1,fillcolor:e.up?RED:BLUE,opacity:S.hi===e.n?.18:.07,line:{width:0},layer:'below'}));
  const lay={height:mob?(norm?330:290):420,margin:{l:mob?40:52,r:12,t:norm&&!mob?44:36,b:norm&&mob?62:36},paper_bgcolor:'#fffdf7',plot_bgcolor:'#fffdf7',shapes,showlegend:norm,legend:{orientation:'h',x:mob?0:0.08,y:mob?-0.14:1.11,font:{size:mob?10.5:11.5}},
    xaxis:{showgrid:false,linecolor:INK,linewidth:2,tickformat:'%Y'},yaxis:{type:S.scale?'linear':'log',tickvals:(S.scale||S.hi)?null:[20,50,100,200,500,1000,2000,5000,10000],title:norm?{text:en?'Start of view = 100':'보이는 구간 시작 = 100',font:{size:11}}:null,gridcolor:'#e3dccb',griddash:'dot',tickformat:',.2~f',zeroline:false},
    font:{family:'Pretendard, sans-serif',color:INK3,size:mob?11:12},hoverlabel:{bgcolor:INK,font:{color:'#fff'}}};
  if(S.hi){const [a,b]=span(E.find(e=>e.n===S.hi));lay.xaxis.range=[iso(a),iso(b)];lay.xaxis.tickformat='%Y.%m';
    const vv=tr.filter(t=>t.mode==='lines').map(t=>vis.map(i=>t.y[ix.indexOf(i)])).flat().filter(v=>v);lay.yaxis.range=S.scale?[Math.min(...vv)*0.6,Math.max(...vv)*1.15]:[Math.log10(Math.min(...vv)*0.6),Math.log10(Math.max(...vv)*1.15)];}
  Plotly.react('t8-plot',tr,lay,{displayModeBar:false,responsive:true});
  document.querySelectorAll('.t8-list li').forEach(li=>{const e=E.find(e=>'t8-e'+e.n===li.id);li.hidden=!(S.ev===0||(S.ev===1)===e.up);});
  document.querySelectorAll('.t8-mini tbody tr').forEach(tr=>tr.hidden=!all&&+tr.dataset.i!==one);   // 사건 표 = 고른 지수 한 줄(4개 모두면 4줄)
  document.querySelectorAll('.t8-seg[data-k="idx"] button').forEach(b=>+b.dataset.i===S.idx?b.setAttribute('aria-pressed','true'):b.removeAttribute('aria-pressed'));   // 그래프 위·목록 위 버튼을 한 상태로
  document.querySelector('.t8-krw').hidden=S.idx!==0;   // 원화 S&P는 S&P를 골랐을 때만
}
draw();
const pick=n=>{document.querySelectorAll('.t8-list li').forEach(li=>li.classList.toggle('is-on',li.id==='t8-e'+n));const li=document.getElementById('t8-e'+n);if(li)li.scrollIntoView({behavior:'smooth',block:'center'});};
document.getElementById('t8-plot').on('plotly_click',ev=>{const p=ev.points[0];if(p.customdata)pick(p.customdata);});
const show=n=>{S.hi=n;draw();document.getElementById('t8-chartbox').scrollIntoView({behavior:'smooth',block:'center'});};
document.querySelectorAll('.t8-show').forEach(b=>b.onclick=()=>show(+b.dataset.n));
document.querySelectorAll('.t8-seg button').forEach(b=>b.onclick=()=>{const g=b.parentNode;g.querySelectorAll('button').forEach(x=>x.removeAttribute('aria-pressed'));b.setAttribute('aria-pressed','true');
  const k=g.dataset.k;if(k in S){S[k]=+b.dataset.i;S.hi=null;draw();}});
document.getElementById('t8-krw').onchange=ev=>{S.krw=ev.target.checked;draw();};
window.T8={pick,show,set:(k,v)=>{S[k]=v;draw();}};
// 위기 겹쳐 보기(예시 모양)
const crisis=[['1987',-34,60,200],['2000',-49,640,1700],['2008',-57,370,1400],['2020',-34,23,150],['2022',-25,190,500]];
Plotly.newPlot('t8-over-plot',crisis.map(([n,dd,tb,rec],k)=>{const xs=[],ys=[];for(let d=0;d<=1000;d+=5){let y=d<=tb?dd*Math.sin(d/tb*Math.PI/2):dd*Math.max(0,1-(d-tb)/(rec-tb));xs.push(d);ys.push(+(y*(1+rnd()*.06)).toFixed(1));}
  return {type:'scatter',mode:'lines',x:xs,y:ys,name:n,line:{width:k===4?2.6:1.6,color:[BLUE,'#2bb3c0','#f4c44e','#ff8a3d',RED][k]},hovertemplate:n+' · %{x}'+(en?' days':'일')+' %{y:.1f}%<extra></extra>'};}),
 {height:mob?280:360,margin:{l:44,r:12,t:mob?70:52,b:40},paper_bgcolor:'#fffdf7',plot_bgcolor:'#fffdf7',legend:{orientation:'h',x:mob?0:0.1,y:mob?1.3:1.16},font:{family:'Pretendard, sans-serif',color:INK3,size:12},
  xaxis:{title:{text:en?'Days from the peak':'고점부터 지난 날',font:{size:12}},showgrid:false,linecolor:INK,linewidth:2},yaxis:{ticksuffix:'%',gridcolor:'#e3dccb',griddash:'dot',tickformat:',.2~f',zeroline:true,zerolinecolor:INK}},
 {displayModeBar:false,responsive:true});
})();
