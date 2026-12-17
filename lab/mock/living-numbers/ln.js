// S2 살아 있는 글 시안: 글 맨 위 '숫자 기준일' 한 줄 + '최신 숫자' 칸(LN_PLAN: A 본문 첫 섹션 위 / B 오른쪽 옆 칸 / C 글 끝 정리 위)
(()=>{
const D = window.LN_DATA, P = window.LN_PLAN || 'A', en = location.pathname.startsWith('/en');
const stale = D.status === 'stale';
const T = en ? {basis:'Numbers in this post are as of '+D.wrote, jump:'Latest numbers ↓', head:'Latest numbers', col:'', wrote:'In post', upd:'Updated daily · as of '+D.updated,
    src:'Prices: Yahoo Finance (price only, no dividends) · Fee and net assets: fund issuer', key:'Small grey number = in the post ('+D.wrote+', the text keeps it as written)',
    staleMsg:'Paused: today’s check failed, so the numbers are hidden until it passes. Last update '+D.updated+'.'}
  : {basis:'이 글의 숫자는 '+D.wrote+' 기준', jump:'최신 숫자 ↓', head:'최신 숫자', col:'', wrote:'글 쓴 날', upd:'매일 갱신 · '+D.updated+' 기준',
    src:'가격: Yahoo Finance(배당 빼고 가격만) · 운용보수·순자산: 운용사 공시', key:'작은 회색 숫자 = 글 쓴 날('+D.wrote+') 값, 본문은 그대로 둡니다',
    staleMsg:'오늘 자료 확인이 실패해 숫자를 잠시 감췄습니다. 마지막 갱신 '+D.updated+'.'};
const cls = (v,r)=> r.sign ? (/^[−-]/.test(v)?' class="is-down"':/^\+/.test(v)?' class="is-up"':'') : '';
const val = (r,i)=> en && r.nowEn ? r.nowEn[i] : r.now[i];
const old = (r,i)=> (en && r.wroteEn ? r.wroteEn : r.wrote)[i];
const table = '<table class="o-ln-t"><thead><tr><th>'+T.col+'</th>'+D.tickers.map(t=>'<th>'+t+'</th>').join('')+'</tr></thead><tbody>'+
  D.rows.map(r=>'<tr><th>'+(en?r.en:r.ko)+'</th>'+D.tickers.map((t,i)=>'<td'+(stale?'':cls(r.now[i],r))+'>'+(stale?'—':val(r,i))+
    (old(r,i)?'<small>'+old(r,i)+'</small>':'')+'</td>').join('')+'</tr>').join('')+'</tbody></table>';
const box = '<section class="o-ln'+(stale?' is-stale':'')+'" id="o-ln" aria-label="'+T.head+'">'+
  '<div class="o-ln-h"><span class="o-px">LIVE</span><b>'+T.head+'</b><span class="o-ln-d">'+(stale?'—':T.upd)+'</span></div>'+
  (stale?'<p class="o-ln-stale">'+T.staleMsg+'</p>':'')+table+
  '<p class="o-ln-f"><span class="o-ln-key">'+T.key+'</span><br>'+T.src+'</p></section>';
// 1) 글 맨 위 한 줄: 날짜 줄(o-meta) 끝에 붙임 - 화면 높이 그대로
const meta = document.querySelector('.o-meta');
if (meta) { const s=document.createElement('p'); s.className='o-ln-basis'; s.innerHTML='<span>'+T.basis+'</span><a href="#o-ln">'+T.jump+'</a>'; meta.appendChild(s); }
// 2) 칸 자리
const c = document.querySelector('.wp-block-post-content');
const h3s = [...c.querySelectorAll(':scope > h3')];
const wrap = document.createElement('div'); wrap.innerHTML = box; const el = wrap.firstChild;
if (P==='A') { let n=h3s[0]; while(n.previousElementSibling && n.previousElementSibling.tagName==='DIV' && !n.previousElementSibling.className) n=n.previousElementSibling; c.insertBefore(el, n); }
if (P==='C') { const end=h3s.find(h=>/END/.test(h.textContent)); let n=end; while(n.previousElementSibling && n.previousElementSibling.tagName==='DIV' && !n.previousElementSibling.className) n=n.previousElementSibling; c.insertBefore(el, n); }
if (P==='B') { const rail=document.querySelector('.o-rail-in'); el.classList.add('o-rcard','is-rail'); rail.insertBefore(el, rail.firstChild); }
})();
