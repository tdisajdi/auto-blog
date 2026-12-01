// G20 재정 페이지 시안 - window.G20(lab/fiscal_g20.json 실제 값)으로 화면을 그림. 색은 클래스(t0~t4)로만 - fiscal_g20.py가 클래스 이름만 내보내면 됨.
(()=>{
const en = location.pathname.startsWith('/en');
const D = window.G20, Y = D.year, PAST = Y - 10;
const lv = t => t < 20 ? 0 : t < 40 ? 1 : t < 60 ? 2 : t < 80 ? 3 : 4;
const LV = en ? ['Cold','Cool','Mild','Warm','Hot'] : ['차가움','서늘함','보통','따뜻함','뜨거움'];
const IND = [['debt', en?'Government debt':'정부부채', en?'% of GDP':'GDP 대비', '%'], ['balance', en?'Budget balance':'재정수지', en?'% of GDP':'GDP 대비', '%'],
  ['ca', en?'Current account':'경상수지', en?'% of GDP':'GDP 대비', '%'], ['cpi', en?'Inflation':'물가 상승률', en?'yearly':'한 해', '%'], ['reserves', en?'FX reserves':'외환보유액', en?'months of imports':'수입 몇 달 치', 'mo']];
const unit = (u, v, d) => u === '%' ? (d ? '%p' : '%') : (en ? ' mo' : '개월');
const fmt = (v, s) => { if (Math.abs(v) < 0.05) v = 0; return (s && v > 0 ? '+' : '') + v.toLocaleString('en', {minimumFractionDigits: 1, maximumFractionDigits: 1}).replace('-', '−'); };
const bar = t => '<span class="g-bar" role="img" aria-label="'+t+'°">' + Array.from({length:20},(_,i)=>{const now=Math.min(19,Math.round(t/100*19));return '<i class="'+(i<=now?'t'+Math.min(4,i*5/20|0):'')+(i===now?' is-now':'')+'"></i>';}).join('') + '</span>';
const cell = (r, k) => { const c = r.cells[k[0]]; if (!c) return '<span class="g-na">'+(en?'no data':'자료 없음')+'</span>';
  const p = r.pcts[k[0]]; const y = c.year < Y ? '<sup>'+c.year+'</sup>' : '';
  return '<b><i class="g-chip t'+(p==null?'x':lv(p))+'" title="'+(p==null?'':p+(en?'th percentile':' 백분위'))+'"></i>'+fmt(c.v)+unit(k[3],c.v)+y+'</b>' + (c.past==null?'':'<small>'+fmt(c.v-c.past,1)+unit(k[3],0,1)+'</small>'); };
const name = r => en ? r.en : r.ko;
const rows0 = D.rows.map((r,i)=>Object.assign(r,{trank:i+1}));
const POS = {USA:[39,-98],CAN:[56,-106],MEX:[23,-102],BRA:[-10,-52],ARG:[-34,-64],GBR:[56,-4],FRA:[46,0],DEU:[53,13],ITA:[41,15],RUS:[60,60],TUR:[39,35],SAU:[24,45],ZAF:[-29,24],IND:[22,79],CHN:[35,104],KOR:[36,128],JPN:[36,138],IDN:[-2,118],AUS:[-25,134]};
const TIP = en ? {temp:'How close the five numbers sit to one extreme among all countries, 0–100° (calculated by ondo). Warm is not a verdict of danger.',
  debt:'What the government owes, divided by the size of the economy in a year (GDP). 100% means debt as large as a year of output.',
  balance:'Government income minus spending in a year, as a share of GDP. Negative means a deficit.',
  ca:'Trade in goods and services plus income from abroad, as a share of GDP. Negative means more money left the country.',
  cpi:'How much prices rose over the year.', reserves:'Foreign currency (gold included) held by the central bank, counted as months of imports it could pay for.'}
 : {temp:'다섯 숫자가 전 세계 나라 가운데 얼마나 한쪽 끝에 있는지를 0~100°로 모은 ondo 계산입니다. 높다고 위험하다는 판정은 아닙니다.',
  debt:'정부가 진 빚을 그 나라 한 해 경제 규모(GDP)로 나눈 값입니다. 100%면 한 해 경제만큼 빚이 있다는 뜻입니다.',
  balance:'정부가 한 해 번 돈에서 쓴 돈을 뺀 값을 GDP로 나눈 것입니다. 마이너스면 적자입니다.',
  ca:'물건·서비스를 사고팔고 해외에서 번 돈까지 합친 나라 밖 거래의 결과(GDP 대비)입니다. 마이너스면 나라 밖으로 나간 돈이 더 많았습니다.',
  cpi:'한 해 동안 물가가 오른 비율입니다.', reserves:'중앙은행이 가진 달러 등 외화(금 포함)로 수입을 몇 달 치 낼 수 있는지입니다.'};
const term = (label, key) => '<span class="o-term" tabindex="0" role="button" aria-label="'+label+': '+TIP[key]+'">'+label+'<span class="o-tip">'+TIP[key]+'</span></span>';
const ST = {sort:'temp', grp:'all'};
const ordered = () => { let r = rows0.filter(x=>ST.grp==='all'||x.group===ST.grp); const k = ST.sort;
  const val = x => k==='temp'?x.temp : k==='gdp'?(x.gdp?x.gdp.v:-1) : k==='name'?0 : (x.cells[k]?x.cells[k].v:null);
  if (k==='name') return r.slice().sort((a,b)=>name(a).localeCompare(name(b), en?'en':'ko'));
  const dir = {balance:1, ca:1, reserves:1}[k] ? 1 : -1;   // 지표별: '한쪽 끝'(온도를 올리는 쪽)이 위로
  return r.slice().sort((a,b)=>{const va=val(a),vb=val(b); if(va==null)return 1; if(vb==null)return -1; return dir*(va-vb);}); };
const rows = rows0;
const kr = rows.find(r=>r.iso==='KOR');
const head = document.querySelector('.o-page-head h1, .o-page-head .wp-block-post-title'); if (head) head.textContent = en ? 'G20 fiscal temperature' : 'G20 나라 재정 온도';
const box = document.querySelector('.wp-block-post-content'); if (!box) return;
const top3 = rows.slice(0,3).map(name).join(', ');
const intro = en ? '<p>Five numbers that show the state of a country\'s finances, for 19 G20 countries in one table: government debt, the yearly budget balance, the current account, inflation and foreign exchange reserves. On '+Y+' data the warmest are '+top3+'. Korea is '+kr.temp+'° ('+LV[lv(kr.temp)]+').</p>'
 : '<p>나라 살림이 어떤 상태인지 보여 주는 숫자 다섯 가지를 G20 19개 나라에 대해 한 표에 모았습니다. 정부가 진 빚, 한 해 나라 살림의 적자·흑자, 다른 나라와 거래해 남긴 돈, 물가, 외환보유액입니다. '+Y+'년 자료로 보면 온도가 가장 높은 나라는 '+top3+'입니다. 한국은 '+kr.temp+'°('+LV[lv(kr.temp)]+')입니다.</p>';
const legend = '<div class="g-legend"><span class="g-scale">'+LV.map((l,i)=>'<span><i class="g-chip t'+i+'"></i>'+l+'</span>').join('')+'</span><span class="g-lnote">'+(en?'Small square = where that number sits among all countries (warmer = nearer the extreme). Small line = change from '+PAST+'.':'숫자 앞 작은 네모 = 그 숫자가 전 세계 나라 가운데 어디쯤인지(따뜻할수록 한쪽 끝). 아래 작은 숫자 = '+PAST+'년과의 차이.')+'</span></div>';
// ① 표(PC 기본, 휴대폰 '밀기' 안)
const tbody = () => ordered().map((r,i)=>'<tr id="g-r-'+r.iso+'" class="'+(r.iso==='KOR'?'is-kr':'')+'"><th><span class="g-rank">'+(i+1)+'</span>'+name(r)+'</th><td class="g-temp">'+bar(r.temp)+'<span class="g-deg t'+lv(r.temp)+'">'+r.temp+'°</span><span class="g-lv">'+LV[lv(r.temp)]+'</span></td>'+IND.map(k=>'<td>'+cell(r,k)+'</td>').join('')+'</tr>').join('');
const table = '<div class="g-tablewrap"><table class="g-table"><thead><tr><th>'+(en?'Country':'나라')+'</th><th>'+term(en?'Temperature':'온도','temp')+'</th>'+IND.map(k=>'<th>'+term(k[1],k[0])+'<small>'+k[2]+'</small></th>').join('')+'</tr></thead><tbody id="g-tbody">'+tbody()+'</tbody></table></div>';
// ② 휴대폰 '목록 + 펼치기' 안
const litems = () => ordered().map((r,i)=>'<li id="g-l-'+r.iso+'" class="'+(r.iso==='KOR'?'is-kr':'')+'"><details'+(r.iso==='KOR'?' open':'')+'><summary><span class="g-rank">'+(i+1)+'</span><b class="g-name">'+name(r)+'</b>'+bar(r.temp)+'<span class="g-deg t'+lv(r.temp)+'">'+r.temp+'°</span></summary><dl>'+
 IND.map(k=>'<dt>'+term(k[1],k[0])+' <small>'+k[2]+'</small></dt><dd>'+cell(r,k)+'</dd>').join('')+'</dl></details></li>').join('');
const list = '<ol class="g-list" id="g-litems">'+litems()+'</ol>';
// ③ 휴대폰 '나라 카드' 안
const cards = '<div class="g-cards">'+rows.map((r,i)=>'<div class="g-card '+(r.iso==='KOR'?'is-kr':'')+'"><div class="g-chead t'+lv(r.temp)+'"><span class="g-code">'+r.iso+'</span><span>'+(i+1)+' · '+name(r)+'</span></div><div class="g-cbody">'+bar(r.temp)+'<p class="g-ctemp"><span class="g-deg">'+r.temp+'°</span> '+LV[lv(r.temp)]+'</p><dl>'+
 IND.map(k=>'<dt>'+k[1]+'</dt><dd>'+cell(r,k)+'</dd>').join('')+'</dl></div></div>').join('')+'</div>';
const T = en ? {how:'How to read this table', h1:'<p><strong>Temperature</strong> combines how close the five numbers sit to one extreme among all countries. More debt, bigger deficits, higher inflation and smaller reserves read warmer. Warm is not a verdict of danger: a country like Japan borrows mostly at home in its own currency, which this table does not capture.</p>',
  meth:'How the temperature is calculated', m1:'<p>For each number we take every country with a '+Y+' value and count what share is less extreme (percentile, 0–100). The temperature is the plain average of the five percentiles. Under 20° cold, under 40° cool, under 60° mild, under 80° warm, above that hot. No temperature with fewer than three numbers.</p>',
  warn:'Notes', w1:'<ul><li>The EU and the African Union are G20 members but not countries, so they are left out.</li><li>The latest IMF values can include estimates that later editions revise.</li><li>Some countries\' latest value is from an earlier year (shown as a small year): Russia (2024).</li></ul>', src:'Data sources', disc:'This page organises public data for information only and does not recommend buying or selling anything.'}
 : {how:'이 표를 읽는 법', h1:'<p><strong>온도</strong>는 다섯 숫자가 전 세계 나라들 가운데 얼마나 한쪽 끝에 있는지를 하나로 모은 것입니다. 빚이 많을수록, 적자가 클수록, 경상수지 적자가 클수록, 물가가 높을수록, 외환보유액이 적을수록 높게 잡힙니다. 높다고 위험하다는 판정은 아닙니다. 예를 들어 일본처럼 빚이 아주 많아도 대부분을 자기 나라 안에서 자기 나라 돈으로 빌린 경우는 같은 숫자라도 사정이 다를 수 있는데, 이 표는 그런 차이까지 담지는 않습니다.</p>',
  meth:'온도 계산 방법', m1:'<p>지표마다 '+Y+'년 값이 있는 전 세계 나라를 모아, 이 나라보다 덜 극단적인 나라가 몇 %인지를 셉니다(백분위, 0~100). 다섯 지표의 백분위를 같은 무게로 평균한 값이 온도(°)입니다. 20° 미만 차가움, 40° 미만 서늘함, 60° 미만 보통, 80° 미만 따뜻함, 그 이상은 뜨거움으로 부릅니다. 지표가 3개보다 적으면 온도를 내지 않습니다.</p>',
  warn:'자료를 볼 때 주의할 점', w1:'<ul><li>G20에는 유럽연합과 아프리카연합도 들어 있지만, 나라가 아니라 이 표에서는 뺐습니다.</li><li>IMF 자료의 최근 연도 값에는 각 나라 통계가 확정되기 전의 추정치가 섞여 있을 수 있고, 다음 판에서 고쳐질 수 있습니다.</li><li>일부 나라는 가장 최근 값이 더 이른 연도입니다(작은 연도 표시): 러시아(2024년).</li></ul>', src:'데이터 출처', disc:'이 페이지는 공개 데이터를 정리한 정보 제공용이며, 특정 나라·자산의 매수·매도를 권유하지 않습니다. 투자 판단과 책임은 본인에게 있습니다.'};
function mapHtml(){ const M = window.G20_MAP, c = 6;   // 칸 6px(화면에서 비율로 줄어듦)
  const land = M.map.map((row,y)=>[...row].map((v,x)=>v==='1'?'<rect x="'+x*c+'" y="'+y*c+'" width="'+(c-1)+'" height="'+(c-1)+'"/>':'').join('')).join('');
  const dots = rows0.map(r=>{const [la,lo]=POS[r.iso];const x=Math.floor((lo+180)/M.S)*c, y=Math.floor((M.top-la)/M.S)*c;
    return '<a href="#g-r-'+r.iso+'" class="g-dot t'+lv(r.temp)+'" data-iso="'+r.iso+'"><title>'+name(r)+' '+r.temp+'°</title><rect x="'+(x-3)+'" y="'+(y-3)+'" width="'+(c+5)+'" height="'+(c+5)+'"/></a>';}).join('');
  return '<details class="g-map" open><summary>'+(en?'World map':'세계지도로 보기')+'</summary><svg viewBox="0 0 '+M.cols*c+' '+M.rows*c+'" role="img" aria-label="'+(en?'G20 countries on a world map, coloured by temperature':'G20 나라를 온도 색으로 찍은 세계지도')+'"><g class="g-land">'+land+'</g>'+dots+'</svg><p class="g-maphint">'+(en?'Tap a square to jump to that country.':'네모를 누르면 표의 그 나라로 갑니다.')+'</p></details>'; }
const segb = (k, arr) => '<div class="g-seg" data-k="'+k+'">'+arr.map(([v,l])=>'<button type="button" data-v="'+v+'"'+(ST[k]===v?' aria-pressed="true"':'')+'>'+l+'</button>').join('')+'</div>';
const ctrl = '<div class="g-ctrl">'+segb('sort',[['temp',en?'Temperature':'온도순'],['gdp',en?'Economy size':'경제 규모순'],['name',en?'A–Z':'가나다']])+
  '<label class="g-sel"><span>'+(en?'By number':'지표별')+'</span><select id="g-ind"><option value="">—</option>'+IND.map(k=>'<option value="'+k[0]+'">'+k[1]+'</option>').join('')+'</select></label>'+
  segb('grp',[['all',en?'All':'전체'],['advanced',en?'Advanced':'선진국'],['emerging',en?'Emerging':'신흥국']])+'</div>';
const top3k = k => { const dir = {balance:1, ca:1, reserves:1}[k] ? 1 : -1; return rows0.filter(r=>r.cells[k]).sort((a,b)=>dir*(a.cells[k].v-b.cells[k].v)).slice(0,3); };
const RK = en ? {debt:'Highest government debt',balance:'Largest budget deficit',ca:'Largest current account deficit',cpi:'Highest inflation',reserves:'Smallest FX reserves'}
 : {debt:'정부부채 비율이 가장 높은 3나라',balance:'재정 적자가 가장 큰 3나라',ca:'경상수지 적자가 가장 큰 3나라',cpi:'물가 상승률이 가장 높은 3나라',reserves:'외환보유액이 가장 적은 3나라'};
const ranks = '<div class="g-ranks"><p class="g-ranksh">'+(en?'Rankings by number ('+Y+')':'지표별 순위 ('+Y+'년)')+'</p><ul>'+IND.map(k=>'<li><b>'+RK[k[0]]+'</b>: '+top3k(k[0]).map(r=>name(r)+' '+fmt(r.cells[k[0]].v)+unit(k[3])).join(', ')+'</li>').join('')+'</ul></div>';
const SRC = [['GGXWDG_NGDP','imf'],['GGXCNL_NGDP','imf'],['BCA_NGDPD','imf'],['PCPIPCH','imf'],['FI.RES.TOTL.MO','wb']];
const src = '<div class="g-src"><p class="g-srch">'+T.src+'</p>'+IND.map((k,i)=>'<p>'+k[1]+': <a href="'+(SRC[i][1]==='imf'?'https://www.imf.org/external/datamapper/'+SRC[i][0]+'@WEO':'https://data.worldbank.org/indicator/'+SRC[i][0])+'" rel="noopener nofollow">'+(SRC[i][1]==='imf'?(en?'IMF World Economic Outlook':'IMF 세계경제전망(WEO)'):(en?'World Bank WDI':'세계은행 WDI'))+' '+SRC[i][0]+'</a></p>').join('')+'<p>'+(en?'Temperature: calculated by ondo':'온도 계산: ondo')+'</p></div>';
box.innerHTML = '<div class="g20 g-mode-'+(((location.search+location.hash).match(/scroll|cards|list/)||['list'])[0])+'">' +
 '<p class="g-kick">G20 · FISCAL TEMPERATURE</p><p class="g-sub">'+(en?Y+' values · IMF · World Bank':Y+'년 값 · IMF·세계은행')+'</p>' + intro +
 mapHtml() + ctrl + legend + table + list + cards + ranks +
 '<div class="g-text"><h3>'+(en?'Glossary':'용어 풀이')+'</h3><dl class="g-gloss">'+[['temp',en?'Temperature':'온도']].concat(IND.map(k=>[k[0],k[1]])).map(([k,l])=>'<dt>'+l+'</dt><dd>'+TIP[k]+'</dd>').join('')+'</dl><h3>'+T.warn+'</h3>'+T.w1+'<h3>'+T.how+'</h3>'+T.h1+'<h3>'+T.meth+'</h3>'+T.m1+'</div>' + src + '<p class="g-disc">'+T.disc+'</p></div>';
const redraw = () => { document.getElementById('g-tbody').innerHTML = tbody(); document.getElementById('g-litems').innerHTML = litems(); };
document.querySelectorAll('.g-seg button').forEach(b=>b.onclick=()=>{const g=b.parentNode;g.querySelectorAll('button').forEach(x=>x.removeAttribute('aria-pressed'));b.setAttribute('aria-pressed','true');
  ST[g.dataset.k]=b.dataset.v; if(g.dataset.k==='sort')document.getElementById('g-ind').value=''; redraw();});
document.getElementById('g-ind').onchange=e=>{ if(!e.target.value)return; ST.sort=e.target.value; document.querySelectorAll('.g-seg[data-k="sort"] button').forEach(x=>x.removeAttribute('aria-pressed')); redraw(); };
const go = iso => { const mob = innerWidth <= 620 && document.querySelector('.g-mode-list'); const el = document.getElementById((mob?'g-l-':'g-r-')+iso); if(!el)return;
  document.querySelectorAll('.is-hit').forEach(x=>x.classList.remove('is-hit')); el.classList.add('is-hit'); if(mob){const d=el.querySelector('details'); if(d)d.open=true;}
  el.scrollIntoView({behavior:'smooth',block:'center'}); };
document.querySelectorAll('.g-dot').forEach(a=>a.addEventListener('click',e=>{e.preventDefault();go(a.dataset.iso);}));
document.querySelector('.g20').addEventListener('click',e=>{const t=e.target.closest('.o-term');document.querySelectorAll('.g20 .o-term.is-open').forEach(x=>{if(x!==t)x.classList.remove('is-open');});if(t)t.classList.toggle('is-open');});
if (innerWidth <= 620) document.querySelector('.g-map').removeAttribute('open');
window.G20GO = go;
})();
