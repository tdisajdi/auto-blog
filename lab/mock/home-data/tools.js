// window.homeData(plan, lang): A = 지금 데이터 띠 자리에서 키움 / B = 소개 띠 바로 아래로 올리고 '무엇을 읽을까요'는 최근 글 아래로 / C = 모든 화면 머리글 아래 한 줄
(function(){
const COL=['var(--o-cold)','var(--o-cool)','var(--o-mild)','var(--o-warm)','var(--o-hot)'];
const bk=t=>Math.min(4,Math.floor(t/20)), fg=t=>[1,2,3].includes(bk(t))?'var(--o-ink)':'#fff';
const U=p=>'https://ondo99.com'+p;
function card(c){let mid='';
 if(c.chips)mid='<div class="hd-chips">'+c.chips.map(([n,t,w])=>`<em style="background:${COL[bk(t)]};color:${fg(t)}"><span>${n}</span><b>${t}°</b>${w}</em>`).join('')+'</div>';
 if(c.bars)mid='<ul class="hd-bars">'+c.bars.map(([n,v,p])=>`<li><span>${n}</span><b>${v}</b><i><u></u><s style="left:${p}%"></s></i><small>${p}°</small></li>`).join('')+'</ul>';
 if(c.dd)mid='<ul class="hd-dd">'+c.dd.map(([n,v,s])=>`<li><span>${n}</span><b>${v}</b><small>${s}</small></li>`).join('')+'</ul>';
 return `<a class="hd-card" href="${U(c.url)}"><div class="hd-top"><b>${c.name}</b><span class="o-px">${c.tag}</span><small>${c.date}</small></div><p class="hd-q">${c.q}</p>${mid}<div class="hd-foot"><span>${c.date} 기준</span><i>→</i></div></a>`;}
function row(r){const nm=r.url?`<a href="${U(r.url)}"><strong>${r.name}</strong></a>`:`<strong>${r.name}</strong>`;
 const lk=r.links?'<span class="hd-lk">'+r.links.map(([n,u])=>`<a href="${U(u)}">${n}</a>`).join('')+'</span>':'';
 return `<li${r.mOnly?' class="hd-monly"':''}>${nm}<span class="hd-rq">${r.q}</span>${lk}${r.num?`<em>${r.num}</em>`:''}${r.url?`<a class="hd-go" href="${U(r.url)}" aria-hidden="true" tabindex="-1">→</a>`:''}</li>`;}
function section(d,lang){const s=document.createElement('section');s.className='o-sec hd o-'+lang;s.id='o-data';
 s.innerHTML=`<div class="o-wrap"><div class="o-sec-head"><h2>${d.title}</h2><span class="o-px">${d.tag}</span></div>
 <div class="hd-grid n${d.big.length}">${d.big.map(card).join('')}</div>
 ${d.rows.length?'<ul class="hd-rows">'+d.rows.map(row).join('')+'</ul>':''}
 <a class="hd-all" href="${U(d.allUrl)}">${d.all} →</a></div>`;return s;}
function strip(d){const s=document.createElement('div');s.className='hd-strip';
 s.innerHTML=`<div class="o-wrap"><span class="o-px hd-st">${d.stripLabel==='Today'?'TODAY':'TODAY'}</span><div class="hd-sc">${d.strip.map(([n,v,t])=>`<a href="${U(d.allUrl)}"><span>${n}</span><b>${v}</b>${t>=0?`<i style="background:${COL[bk(t)]}"></i>`:''}</a>`).join('')}</div><a class="hd-sa" href="${U(d.allUrl)}">ALL DATA →</a></div>`;return s;}
window.homeData=function(plan,lang){const d=window.HD[lang];
 const old=document.querySelector(lang==='ko'?'.o-databand':'.o-boardband');
 const topic=[...document.querySelectorAll('section.o-sec')].find(x=>!x.id&&x.querySelector('.o-cats'));
 const latest=document.getElementById('o-latest');
 if(plan==='A'){old.replaceWith(section(d,lang));}
 if(plan==='B'){old.remove();document.querySelector('.o-intro').after(section(d,lang));if(topic&&latest){latest.after(topic);topic.classList.add('hd-topic-low');}
   const nav=document.getElementById('o-nav'),dl=nav&&nav.querySelector('a.o-ko[href$="/data/"]');if(dl){nav.prepend(dl);dl.classList.add('hd-nav-data');}}
 if(plan==='C'){const h=document.querySelector('header.wp-block-template-part');h.after(strip(d));}
};
})();
