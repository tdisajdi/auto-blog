// 사용: node shoot.js  - 온도판 페이지 틀 위에 G20 시안을 얹어 찍음(자료 = lab/fiscal_g20.json 실제 값)
const {chromium}=require('playwright');const fs=require('fs');
const data='window.G20='+fs.readFileSync('../../fiscal_g20.json','utf8');
const shots=[['ko-pc',1440,'/ondo-board/'],['en-pc',1440,'/en/ondo-board-en/'],['ko-m-list',390,'/ondo-board/?m=list'],['ko-m-scroll',390,'/ondo-board/?m=scroll'],['ko-m-cards',390,'/ondo-board/?m=cards'],['en-m-list',390,'/en/ondo-board-en/?m=list']];
(async()=>{const b=await chromium.launch();
 for(const [n,w,path] of shots){const ctx=await b.newContext({viewport:{width:w,height:w>800?900:844},deviceScaleFactor:2});const pg=await ctx.newPage();
  await pg.goto('https://ondo99.com'+path,{waitUntil:'networkidle',timeout:60000}).catch(()=>{});
  await pg.addScriptTag({content:data});await pg.addScriptTag({path:'worldmap.js'});await pg.addScriptTag({path:'g20.js'});
  await pg.evaluate(c=>{const s=document.createElement('style');s.textContent=c;document.body.appendChild(s);},fs.readFileSync('g20.css','utf8'));
  await pg.waitForTimeout(700);
  const r=await pg.evaluate(()=>({ov:document.documentElement.scrollWidth-document.documentElement.clientWidth,H:document.body.scrollHeight,tbl:[...document.querySelectorAll('.g-tablewrap,.g-list,.g-cards')].map(e=>e.offsetHeight)}));
  console.log(n,JSON.stringify(r));await pg.screenshot({path:`g20-${n}.png`,fullPage:true});
  if(n==='ko-pc'){await pg.click('.g-seg[data-k="sort"] button[data-v="gdp"]');await pg.evaluate(()=>{document.querySelector('.g-table thead th:nth-child(3) .o-term').classList.add('is-open');document.querySelector('.g-ctrl').scrollIntoView();window.scrollBy(0,-20);});await pg.waitForTimeout(300);await pg.screenshot({path:'g20-ko-pc-tip.png'});
    await pg.evaluate(()=>{document.querySelectorAll('.o-term.is-open').forEach(x=>x.classList.remove('is-open'));document.documentElement.style.scrollBehavior='auto';window.G20GO('KOR');});await pg.waitForTimeout(2000);await pg.screenshot({path:'g20-ko-pc-map-kor.png'});}
  if(n==='ko-m-list'){await pg.evaluate(()=>{document.querySelector('.g-map').open=true;document.querySelector('.g-map').scrollIntoView();});await pg.waitForTimeout(300);await pg.screenshot({path:'g20-ko-m-list-map.png'});}await ctx.close();}
 await b.close();})();
