// 사용: node shoot.js - 지금 첫 화면 위에 안 A·B·C를 얹어 PC 1440·휴대폰 390, 한·영 캡처 + 최근 글 시작 높이를 숫자로
const {chromium}=require('playwright');const fs=require('fs');
const css=fs.readFileSync('tools.css','utf8');
const go=async(pg,url)=>{await pg.goto(url,{waitUntil:'networkidle',timeout:60000}).catch(()=>{});};
const measure=pg=>pg.evaluate(()=>{const y=e=>e?Math.round(e.getBoundingClientRect().top+scrollY):null;const s=document.getElementById('o-data');
  return {latest:y(document.getElementById('o-latest')),data:y(s),dataH:s?Math.round(s.getBoundingClientRect().height):null,ov:document.documentElement.scrollWidth-document.documentElement.clientWidth,H:document.documentElement.scrollHeight};});
(async()=>{const b=await chromium.launch();const out={};
 const jobs=[['now','ko'],['A','ko'],['B','ko'],['B','en'],['C','ko']];
 for(const [sn,w,h] of [['pc',1440,900],['m',390,844]]){
  const ctx=await b.newContext({viewport:{width:w,height:h},deviceScaleFactor:2});const pg=await ctx.newPage();
  await pg.route(/i[0-9]\.wp\.com/,r=>{const u=r.request().url().replace(/https:\/\/i[0-9]\.wp\.com\/ondo99\.com/,'https://ondo99.com').split('?')[0];r.continue({url:u}).catch(()=>r.abort());});
  for(const [plan,lang] of jobs){
   await go(pg,lang==='ko'?'https://ondo99.com/':'https://ondo99.com/en/');
   if(plan!=='now'){await pg.addScriptTag({path:'data.js'});await pg.addScriptTag({path:'tools.js'});
     await pg.evaluate(([c,p,l])=>{const s=document.createElement('style');s.textContent=c;document.body.appendChild(s);window.homeData(p,l);},[css,plan,lang]);}
   await pg.evaluate(()=>document.fonts.ready);await pg.waitForTimeout(400);
   const m=await measure(pg);out[`${plan}-${lang}-${sn}`]=m;console.log(plan,lang,sn,JSON.stringify(m));
   // 최근 글 머리 + 조금까지 한 장
   const bottom=Math.min(m.H,(m.latest||1400)+(sn==='m'?260:300));
   await pg.screenshot({path:`${plan}-${lang}-${sn}.png`,fullPage:true,clip:{x:0,y:0,width:w,height:bottom}});
  }
  // B 메뉴: 데이터를 맨 앞으로 (PC 머리글 / 휴대폰 메뉴 연 모습)
  await go(pg,'https://ondo99.com/');await pg.addScriptTag({path:'data.js'});await pg.addScriptTag({path:'tools.js'});
  await pg.evaluate(([c])=>{const s=document.createElement('style');s.textContent=c;document.body.appendChild(s);window.homeData('B','ko');},[css]);
  if(sn==='m'){await pg.click('.o-menu-btn');await pg.waitForTimeout(300);await pg.screenshot({path:'B-ko-menu-m.png',clip:{x:0,y:0,width:w,height:420}});}
  else await pg.screenshot({path:'B-ko-menu-pc.png',clip:{x:0,y:0,width:w,height:72}});
  console.log('nav',sn,await pg.evaluate(()=>[...document.querySelectorAll('#o-nav a')].filter(a=>a.offsetParent).map(a=>a.textContent.trim()).join(' | ')));
  // C: 글 화면에도 한 줄이 붙는 모습
  await go(pg,'https://ondo99.com/sp500-etf-compare/');
  await pg.addScriptTag({path:'data.js'});await pg.addScriptTag({path:'tools.js'});
  await pg.evaluate(([c])=>{const s=document.createElement('style');s.textContent=c;document.body.appendChild(s);window.homeData('C','ko');},[css]);
  await pg.waitForTimeout(400);console.log('C post',sn,JSON.stringify(await measure(pg)));
  await pg.screenshot({path:`C-ko-post-${sn}.png`});
  await ctx.close();}
 fs.writeFileSync('heights.json',JSON.stringify(out,null,1));await b.close();})();
