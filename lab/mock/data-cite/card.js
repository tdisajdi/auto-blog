// S1 시안 ②: 표를 그대로 담은 그림 카드 1200×675 (A 종이 / B 온도판). 화면의 표를 읽어 그림 - 적용 때는 깃허브 실행이 같은 표 자료로 PNG를 만듦.
window.makeCard = (o)=>{   // o = {plan:'A'|'B', en, signCols(오르내림 색을 칠할 칸 - 가격 변화만), title, sub, cols, rows, more, date, src, url}
  const old=document.getElementById('o-card'); if(old) old.remove();
  const sign = v => /^[-−]\d/.test(v) ? 'dn' : /^\+\d/.test(v) ? 'up' : '';
  const L = o.en ? {as:'as of', src:'Source', more:n=>'+ '+n+' more rows at', tag:'DATA'} : {as:'기준', src:'자료', more:n=>'외 '+n+'개 · 전체 표', tag:'DATA'};
  const tbl = '<table><thead><tr>'+o.cols.map(c=>'<th>'+c+'</th>').join('')+'</tr></thead><tbody>'+
    o.rows.map(r=>'<tr>'+r.map((v,i)=>i?'<td class="'+((o.signCols||[]).includes(i)?sign(v):'')+'">'+v+'</td>':'<th>'+v+'</th>').join('')+'</tr>').join('')+'</tbody></table>';
  const band = '<div class="c-band"><b>ONDO99.COM/DATA</b><span>'+(o.en?L.as+' '+o.date:o.date+' '+L.as)+'</span><span>'+L.src+' '+o.src+'</span></div>';
  const more = o.more ? '<p class="c-more">'+L.more(o.more)+' '+o.url+'</p>' : '';
  const el=document.createElement('div'); el.id='o-card'; el.className='c-'+o.plan;
  el.innerHTML = o.plan==='A'
    ? '<div class="c-in"><div class="c-head"><span class="c-tag">'+L.tag+'</span><h1>'+o.title+'</h1><p>'+o.sub+'</p></div>'+tbl+more+'</div>'+band
    : '<div class="c-top"><span class="c-logo"><i></i>ONDO DATA</span><h1>'+o.title+'</h1><p>'+o.sub+'</p></div><div class="c-mid"><div class="c-tcard">'+tbl+'</div>'+more+'</div>'+
      '<div class="c-heat"><i></i><i></i><i></i><i></i><i></i></div>'+band;
  document.body.appendChild(el); return el;
};
