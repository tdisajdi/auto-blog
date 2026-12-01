(()=>{
const en = location.pathname.startsWith('/en');
// ① 첫 화면 띠 (대문 바로 아래, 2줄)
const hero = document.querySelector('.o-hero');
if (hero) {
  const b = document.createElement('section'); b.className = 'o-intro';
  b.innerHTML = '<div class="o-wrap"><span class="o-intro-tag">HELLO</span><div class="o-intro-txt">' +
   (en ? '<p class="o-intro-1">Markets heat up and cool down every day. ondo takes that temperature, with numbers rather than hunches.</p>'
       + '<p class="o-intro-2">And for each country, we are collecting one of its paintings in pixels. <a href="/en/about-ondo-en/#o-postcards">See the collection&nbsp;→</a></p>'
       : '<p class="o-intro-1">시장은 매일 뜨거웠다 식었다 합니다. 온도는 그 온도를 재는 블로그예요. 감 말고 숫자로요.</p>'
       + '<p class="o-intro-2">그리고 나라마다 그 나라 그림을 도트로 하나씩 모으는 중이에요. <a href="/about-ondo/#o-postcards">모은 그림 보기&nbsp;→</a></p>') +
   '</div></div>';
  hero.after(b);
}
// ② 소개 페이지: 맨 위 전문 + 엽서 모음
const body = document.querySelector('.wp-block-post-content, .entry-content');
if (body && /about-ondo/.test(location.pathname)) {
  const cards = [
    ['KOREA', en ? 'https://ondo99.com/wp-content/uploads/2026/11/cover_art_60016827.png' : 'https://ondo99.com/wp-content/uploads/2026/12/cover_art_95631837.png', en ? '/en/2026/11/27/samsung-electronics-company-overview-revenue-drawdown-dividends/' : '/2026/11/30/sk-hynix-overview-revenue-mdd-dividend/', en ? 'Korea' : '한국'],
    ['USA', en ? 'https://ondo99.com/wp-content/uploads/2026/11/cover_art_39713512.png' : 'https://ondo99.com/wp-content/uploads/2026/11/cover_art_77350206.png', en ? '/en/2026/11/25/3x-leveraged-etf-long-term-holding/' : '/2026/11/25/3x-leverage-etf-long-term-holding/', en ? 'United States' : '미국'],
  ];
  const lead = en
   ? '<p>Markets heat up and cool down every day.<br>ondo is a blog that takes that temperature. With numbers, not hunches.<br>And for each country, we are collecting one of its paintings in pixels.<br>Once they are all here, they might add up to a small map of the world.</p>'
   : '<p>시장은 매일 뜨거웠다 식었다 합니다.<br>온도는 그 온도를 재는 블로그예요. 감 말고 숫자로요.<br>그리고 나라마다 그 나라 그림을 도트로 하나씩 모으는 중이에요.<br>다 모으면 작은 세계 지도가 될지도요.</p>';
  const box = document.createElement('div');
  box.innerHTML = '<div class="o-about-lead">' + lead + '</div>' +
   '<div class="o-postcards" id="o-postcards"><p class="o-pc-head"><span>COLLECTION</span><b>' + (en ? cards.length + ' countries so far' : '지금까지 ' + cards.length + '개 나라') + '</b></p><div class="o-pc-row">' +
   cards.map(c => '<a class="o-pcard" href="' + c[2] + '"><i style="background-image:url(' + c[1] + ')"></i><span class="o-pc-name">' + c[0] + '</span><small>' + (en ? 'Latest post from ' : '') + c[3] + (en ? '' : ' 그림이 들어간 최근 글') + '</small></a>').join('') +
   '<span class="o-pcard is-next" aria-hidden="true"><i></i><span class="o-pc-name">NEXT ?</span><small>&nbsp;</small></span></div></div>';
  body.prepend(...box.childNodes);
}
})();
