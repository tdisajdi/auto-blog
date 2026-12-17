// S1 시안 ①: 표마다 'CSV 내려받기 · 인용 문구 복사 · 그림 카드' 줄. CSV는 화면의 표를 그대로 읽어 만듦(표와 어긋날 일이 없음).
(()=>{
const en = window.CITE_EN || location.pathname.startsWith('/en');   // 영어 표 페이지는 아직 없음 - 시안은 CITE_EN으로 영어 문구만 봄
const M = window.CITE_META || {};   // {name, nameEn, date, src, srcEn} - 적용 때는 표를 만드는 코드가 data-* 로 넣음
const url = location.origin + location.pathname;
const T = en ? {csv:'Download CSV', cite:'Copy citation', card:'Image card', copied:'Copied', as:'as of', src:'Source', hint:'Paste this line under the numbers you use - the link keeps the source with them.'}
             : {csv:'CSV 내려받기', cite:'인용 문구 복사', card:'그림 카드', copied:'복사했습니다', as:'기준', src:'자료', hint:'숫자를 옮겨 쓸 때 이 한 줄을 같이 붙여 주세요. 주소가 같이 가서 출처가 남습니다.'};
const text = t => (t.innerText||t.textContent).replace(/\s+/g,' ').trim();
const csvOf = tb => '\ufeff' + [...tb.rows].map(r=>[...r.cells].map(c=>{let v=text(c);return /[",\n]/.test(v)?'"'+v.replace(/"/g,'""')+'"':v;}).join(',')).join('\r\n');
const boxes = [...document.querySelectorAll('.wp-block-post-content .g-tablewrap, .wp-block-post-content .ondo-calc')];
boxes.forEach((bx,k)=>{
  const tb = bx.querySelector('table'); if(!tb) return;
  const cap = (bx.querySelector(':scope > p')||{}).textContent || (bx.previousElementSibling&&bx.previousElementSibling.tagName==='H2'?bx.previousElementSibling.textContent:'');
  const name = (en?M.nameEn:M.name) + (cap?' - '+cap.replace(/\s*\(.*?\)\s*$/,'').trim():'');
  const line = en ? `ondo99, “${name}”, ${T.as} ${M.date}. ${url}`
                  : `ondo99, 「${name}」, ${M.date} ${T.as}, ${url}`;
  const row = document.createElement('div'); row.className='o-cite'; row.id = k?'o-cite-'+(k+1):'o-cite';
  row.innerHTML = '<div class="o-cite-bar"><span class="o-cite-tag">CITE</span>'+
    '<button type="button" data-a="csv">'+T.csv+' <i aria-hidden="true">↓</i></button>'+
    '<button type="button" data-a="cite">'+T.cite+' <i aria-hidden="true">⧉</i></button>'+
    '<a href="#card" data-a="card">'+T.card+' <i aria-hidden="true">↓</i></a>'+
    '<span class="o-cite-meta">'+(en?T.as+' '+M.date:M.date+' '+T.as)+' · '+T.src+' '+(en?M.srcEn:M.src)+'</span></div>'+
    '<div class="o-cite-box" hidden><code>'+line+'</code><span class="o-cite-ok">✓ '+T.copied+'</span><p>'+T.hint+'</p></div>';
  bx.after(row);
  row.querySelector('[data-a=csv]').onclick=()=>{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([csvOf(tb)],{type:'text/csv;charset=utf-8'}));a.download=(location.pathname.split('/').filter(Boolean).pop()||'ondo')+(k?'-'+(k+1):'')+'-'+M.date+'.csv';a.click();};
  row.querySelector('[data-a=cite]').onclick=()=>{row.querySelector('.o-cite-box').hidden=false;try{navigator.clipboard.writeText(line);}catch(e){}};
  row.CSV = ()=>csvOf(tb);
});
window.CITE = {boxes:()=>document.querySelectorAll('.o-cite')};
})();
