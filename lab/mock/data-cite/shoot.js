// 사용: node shoot.js  - ① 표 페이지·/data/ 위에 인용 줄을 얹어 PC·휴대폰 캡처 ② 화면의 실제 표로 그림 카드 A·B(한·영) 1200×675
const {chromium}=require('playwright');const fs=require('fs');
const CSS=f=>fs.readFileSync(f,'utf8');
const META={'sp500-etf-compare':{name:'S&P500 ETF 비교',nameEn:'S&P 500 ETFs listed in Korea',date:'2026-12-15',src:'KRX·네이버 증권',srcEn:'KRX, Naver Securities'},
            'large-cap-ratio-table':{name:'미국·한국 대형주 비교표',nameEn:'US and Korean large caps',date:'2026-12-15',src:'Yahoo Finance',srcEn:'Yahoo Finance'}};
const inject=async(pg,files)=>{for(const f of files.filter(f=>f.endsWith('.js')))await pg.addScriptTag({path:f});
  await pg.evaluate(c=>{const s=document.createElement('style');s.textContent=c;document.body.appendChild(s);},files.filter(f=>f.endsWith('.css')).map(CSS).join('\n'));};
(async()=>{const b=await chromium.launch();
 for(const [sn,w,h] of [['pc',1440,900],['m',390,844]]){
  const ctx=await b.newContext({viewport:{width:w,height:h},deviceScaleFactor:2});const pg=await ctx.newPage();
  for(const slug of Object.keys(META)){
   await pg.goto('https://ondo99.com/'+slug+'/',{waitUntil:'networkidle',timeout:60000}).catch(()=>{});
   await pg.evaluate(m=>{window.CITE_META=m;},META[slug]); await inject(pg,['cite.js','cite.css']);
   await pg.evaluate(()=>document.querySelector('.o-cite [data-a=cite]').click()); await pg.waitForTimeout(400);
   const r=await pg.evaluate(()=>{const t=document.querySelector('.wp-block-post-content table').getBoundingClientRect();return {y:t.top+scrollY,ov:document.documentElement.scrollWidth-document.documentElement.clientWidth,n:document.querySelectorAll('.o-cite').length,csv:document.querySelector('.o-cite').CSV().split('\r\n').slice(0,2).join(' / ')}});
   console.log(sn,slug,JSON.stringify(r));
   await pg.evaluate(y=>window.scrollTo(0,y),Math.max(0,r.y+(sn==='m'?260:300)));await pg.waitForTimeout(300);
   await pg.screenshot({path:`cite-${slug}-${sn}.png`});
  }
  // 영어 문구(영어 표 페이지가 생기면 쓸 모양) - 한국어 페이지 위에 영어 줄만
  await pg.goto('https://ondo99.com/large-cap-ratio-table/',{waitUntil:'networkidle',timeout:60000}).catch(()=>{});
  await pg.evaluate(m=>{window.CITE_META=m;window.CITE_EN=true;},META['large-cap-ratio-table']); await inject(pg,['cite.js','cite.css']);
  await pg.evaluate(()=>{const c=document.querySelector('.o-cite');c.querySelector('[data-a=cite]').click();c.scrollIntoView();window.scrollBy(0,-120);});await pg.waitForTimeout(300);
  await pg.screenshot({path:`cite-en-${sn}.png`});
  await pg.goto('https://ondo99.com/data/',{waitUntil:'networkidle',timeout:60000}).catch(()=>{});
  await inject(pg,['cite.css']);
  await pg.evaluate(()=>{document.querySelectorAll('.dh-list li').forEach(li=>{const s=li.querySelector('a').getAttribute('href').split('/').filter(Boolean).pop();const d=document.createElement('div');d.className='dh-cite';d.innerHTML='<a href="#csv-'+s+'">CSV 내려받기 ↓</a><a href="/'+s+'/#o-cite">인용하기</a>';li.appendChild(d);});
    document.querySelector('.dh-list').scrollIntoView();window.scrollBy(0,-60);});
  await pg.waitForTimeout(300);console.log(sn,'data ov',await pg.evaluate(()=>document.documentElement.scrollWidth-document.documentElement.clientWidth));
  await pg.screenshot({path:`cite-data-hub-${sn}.png`});
  await ctx.close();}
 // ② 카드: 화면 표를 읽어 만듦
 const ctx=await b.newContext({viewport:{width:1440,height:900},deviceScaleFactor:1});const pg=await ctx.newPage();
 const grab=async(slug,cols,n)=>{await pg.goto('https://ondo99.com/'+slug+'/',{waitUntil:'networkidle',timeout:60000}).catch(()=>{});
   return pg.evaluate(([cols,n])=>{const t=document.querySelector('.wp-block-post-content table');const R=[...t.rows].map(r=>[...r.cells].map(c=>c.childNodes[0]&&c.querySelector('small')?c.childNodes[0].textContent.trim():c.textContent.replace(/\s+/g,' ').trim()));
     const pick=r=>cols.map(i=>r[i]);return {cols:pick(R[0]),rows:R.slice(1,1+n).map(pick),more:Math.max(0,R.length-1-n)};},[cols,n]);};
 const sp=await grab('sp500-etf-compare',[0,1,3,4,5,6],6);
 const lc=await grab('large-cap-ratio-table',[0,2,3,4,6,8],6);
 const EN={'애플':'Apple','알파벳':'Alphabet','마이크로소프트':'Microsoft','엔비디아':'Nvidia','아마존':'Amazon','메타':'Meta','테슬라':'Tesla','브로드컴':'Broadcom','버크셔 해서웨이':'Berkshire Hathaway','일라이 릴리':'Eli Lilly','JP모건':'JPMorgan'};
 const lcEn={cols:['Company','Op. margin','P/E','10Y max drawdown','1Y price','5Y price'],rows:lc.rows.map(r=>[EN[r[0]]||r[0],r[1],r[2].replace('배',''),r[3],r[4],r[5]].map(v=>v.replace(/\((\d{4})\)/,'($1)'))),more:lc.more};
 const cards=[['sp','ko',{...sp,signCols:[5],title:'S&P500 ETF 비교 (국내 상장, 환노출)',sub:'총보수·순자산·거래대금·괴리율·3개월 수익률',date:'2026-12-15',src:'KRX·네이버 증권',url:'ondo99.com/sp500-etf-compare'}],
   ['lc','ko',{...lc,signCols:[4,5],title:'미국 대형주 실적·주가 비교',sub:'영업이익률·PER·10년 최대 낙폭·1년/5년 주가 변화',date:'2026-12-15',src:'Yahoo Finance',url:'ondo99.com/large-cap-ratio-table'}],
   ['lc','en',{...lcEn,en:true,signCols:[4,5],title:'US large caps: margins, P/E and price',sub:'Operating margin, P/E, 10-year max drawdown, 1Y/5Y price change',date:'2026-12-15',src:'Yahoo Finance',url:'ondo99.com/large-cap-ratio-table'}]];
 await pg.goto('https://ondo99.com/data/',{waitUntil:'networkidle',timeout:60000}).catch(()=>{});
 await inject(pg,['card.js','card.css']);
 await pg.evaluate(async()=>{await Promise.all(['700 36px Galmuri11','400 14px Silkscreen'].map(f=>document.fonts.load(f).catch(()=>{})));});
 console.log('fonts',await pg.evaluate(()=>['700 36px Galmuri11','14px Silkscreen'].map(f=>f+':'+document.fonts.check(f)).join(' ')));
 for(const plan of ['A','B'])for(const [k,lang,o] of cards){await pg.evaluate(o=>window.makeCard(o),{...o,plan});await pg.waitForTimeout(300);
   const fit=await pg.evaluate(()=>{const c=document.getElementById('o-card');const t=c.querySelector('table');return {tw:Math.round(t.getBoundingClientRect().width),ch:c.scrollHeight}});console.log('card',plan,k,lang,JSON.stringify(fit));
   await pg.screenshot({path:`card-${plan}-${k}-${lang}.png`,clip:{x:0,y:0,width:1200,height:675}});}
 await b.close();})();
