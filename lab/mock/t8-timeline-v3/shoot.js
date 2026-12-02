// 사용: node shoot.js <plotly.min.js 경로>  - 온도판 페이지 틀 위에 시안을 얹어 찍음
const {chromium} = require('playwright'); const fs=require('fs');
const PL = process.argv[2];
const pages=[['ko','/ondo-board/'],['en','/en/ondo-board-en/']], sizes=[['pc',1440,900],['m',390,844]];
(async()=>{const b=await chromium.launch();
 for(const [sn,w,h] of sizes){const ctx=await b.newContext({viewport:{width:w,height:h},deviceScaleFactor:2});
  await ctx.route(/i[0-9]\.wp\.com/,async r=>{const u=new URL(r.request().url());try{await r.fulfill({response:await ctx.request.get('https://ondo99.com'+u.pathname.replace(/^\/ondo99\.com/,''))});}catch(e){await r.abort();}});
  const pg=await ctx.newPage();
  for(const [n,path] of pages){await pg.goto('https://ondo99.com'+path,{waitUntil:'networkidle',timeout:60000}).catch(()=>{});
   await pg.addScriptTag({path:PL}); await pg.addScriptTag({path:'events.js'}); await pg.addScriptTag({path:'t8.js'});
   await pg.evaluate(c=>{const s=document.createElement('style');s.textContent=c;document.body.appendChild(s);},fs.readFileSync('t8.css','utf8'));
   await pg.waitForTimeout(1200);
   const ov=await pg.evaluate(()=>document.documentElement.scrollWidth-document.documentElement.clientWidth);
   console.log(n,sn,'ov',ov);
   await pg.screenshot({path:`v3-${n}-${sn}.png`,fullPage:true});
   const H=await pg.evaluate(()=>({all:document.body.scrollHeight, list:document.querySelector('.t8-dec').offsetTop, top:document.getElementById('t8-top').offsetTop}));console.log(n,sn,JSON.stringify(H));
   // 코스피 고름(목록 위 버튼으로 눌러 그래프도 같이 바뀌는지)
   await pg.evaluate(()=>document.querySelector('.t8-idxrow button[data-i="2"]').click());await pg.waitForTimeout(1000);
   const H2=await pg.evaluate(()=>({all:document.body.scrollHeight, list:document.querySelector('.t8-dec').offsetTop, top:document.getElementById('t8-top').offsetTop, graphBtn:document.querySelector('.t8-ctrl .t8-seg[data-k="idx"] [aria-pressed]').dataset.i}));console.log(n,sn,'kospi',JSON.stringify(H2));
   await pg.screenshot({path:`v3-${n}-${sn}-kospi.png`,fullPage:true});
   if(n==='ko'){await pg.evaluate(()=>{document.getElementById('t8-e8').scrollIntoView();window.scrollBy(0,-30);});await pg.waitForTimeout(500);await pg.screenshot({path:`v3-${n}-${sn}-sticky.png`});
     await pg.evaluate(()=>document.querySelector('.t8-idxrow button[data-i="4"]').click());await pg.evaluate(()=>{document.getElementById('t8-e8').scrollIntoView();window.scrollBy(0,-30);});await pg.waitForTimeout(500);await pg.screenshot({path:`v3-${n}-${sn}-sticky-all.png`});}
  } await ctx.close();}
 await b.close();})();
