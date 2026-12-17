// 사용: node shoot.js [now]  - 873(한)·영어판 위에 시안을 얹어 찍음. 'now'면 얹지 않고 지금 모습.
const {chromium}=require('playwright');const fs=require('fs');
const NOW=process.argv[2]==='now';
const pages=[['ko','https://ondo99.com/2026/11/27/voo-qqq-comparison-2026/'],['en','https://ondo99.com/en/2026/11/27/voo-vs-qqq-returns-drawdowns-fees-taxes/']];
const sizes=[['pc',1440,900],['m',390,844]];
const plans=(process.env.PLANS||'A,B,C').split(',');
(async()=>{const b=await chromium.launch();
 for(const [sn,w,h] of sizes){const ctx=await b.newContext({viewport:{width:w,height:h},deviceScaleFactor:2});
  await ctx.route(/i[0-9]\.wp\.com/,async r=>{const u=new URL(r.request().url());try{await r.fulfill({response:await ctx.request.get('https://ondo99.com'+u.pathname.replace(/^\/ondo99\.com/,''))});}catch(e){await r.abort();}});
  const pg=await ctx.newPage();
  for(const [lang,url] of pages){
   for(const plan of NOW?['now']:plans){
    await pg.goto(url,{waitUntil:'networkidle',timeout:60000}).catch(()=>{});
    await pg.evaluate(async()=>{for(let y=0;y<document.body.scrollHeight;y+=700){window.scrollTo(0,y);await new Promise(r=>setTimeout(r,60));}window.scrollTo(0,0);});
    if(plan!=='now'){
     await pg.evaluate(p=>{window.LN_PLAN=p;},plan);
     await pg.addScriptTag({path:'data.js'});await pg.addScriptTag({path:'ln.js'});
     await pg.evaluate(c=>{const s=document.createElement('style');s.textContent=c;document.body.appendChild(s);},fs.readFileSync('ln.css','utf8'));
    }
    await pg.waitForTimeout(900);
    const info=await pg.evaluate(()=>{const c=document.querySelector('.o-ln');const r=c&&c.getBoundingClientRect();
      return {ov:document.documentElement.scrollWidth-document.documentElement.clientWidth, all:document.body.scrollHeight, box:r?[Math.round(r.top+scrollY),Math.round(r.height),Math.round(r.left),Math.round(r.width)]:null,
        h3:Math.round(document.querySelector('.wp-block-post-content h3').getBoundingClientRect().top+scrollY)};});
    console.log(lang,sn,plan,JSON.stringify(info));
    await pg.screenshot({path:`${plan}-${lang}-${sn}.png`,fullPage:true});
    if(plan!=='now'){const t=info.box?Math.max(0,info.box[0]-(sn==='pc'?180:120)):0;await pg.evaluate(y=>window.scrollTo(0,y),t);await pg.waitForTimeout(400);await pg.screenshot({path:`${plan}-${lang}-${sn}-view.png`});}
   }}
  if(!NOW){await pg.goto(pages[0][1],{waitUntil:'networkidle',timeout:60000}).catch(()=>{});await pg.evaluate(()=>{window.LN_PLAN='A';});await pg.addScriptTag({path:'data.js'});await pg.evaluate(()=>{window.LN_DATA.status='stale';window.LN_DATA.updated='2026-12-16';});await pg.addScriptTag({path:'ln.js'});
   await pg.evaluate(c=>{const s=document.createElement('style');s.textContent=c;document.body.appendChild(s);},fs.readFileSync('ln.css','utf8'));await pg.waitForTimeout(600);
   const t=await pg.evaluate(()=>document.getElementById('o-ln').getBoundingClientRect().top+scrollY);await pg.evaluate(y=>window.scrollTo(0,y-60),t);await pg.waitForTimeout(300);await pg.screenshot({path:`stale-ko-${sn}-view.png`});}
  await ctx.close();}
 await b.close();})();
