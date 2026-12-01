// 사용: node shoot.js <css파일|-> <html조각 주입 js파일|-> <접두어>
const {chromium} = require('playwright');
const fs = require('fs');
const [css, inj, pre] = process.argv.slice(2);
const pages = [['home','/'],['about','/about-ondo/'],['en-home','/en/'],['en-about','/en/about-ondo-en/']];
const sizes = [['pc',1440,900],['m',390,844]];
(async()=>{
  const b = await chromium.launch();
  for (const [sn,w,h] of sizes){
    const ctx = await b.newContext({viewport:{width:w,height:h}, deviceScaleFactor:2});
    await ctx.route(/i[0-9]\.wp\.com/, async r=>{ const u=new URL(r.request().url()); const p=u.pathname.replace(/^\/ondo99\.com/,''); try{ const res=await ctx.request.get('https://ondo99.com'+p); await r.fulfill({response:res}); }catch(e){ await r.abort(); } });
    const pg = await ctx.newPage();
    for (const [n,path] of pages){
      await pg.goto('https://ondo99.com'+path,{waitUntil:'networkidle',timeout:60000}).catch(()=>{});
      if (inj!=='-') await pg.evaluate(fs.readFileSync(inj,'utf8'));
      if (css!=='-') await pg.evaluate(c=>{const s=document.createElement('style');s.textContent=c;document.body.appendChild(s);}, fs.readFileSync(css,'utf8'));
      await pg.evaluate(async()=>{for(let y=0;y<document.body.scrollHeight;y+=600){window.scrollTo(0,y);await new Promise(r=>setTimeout(r,120));}window.scrollTo(0,0);});
      await pg.waitForTimeout(800);
      const info = await pg.evaluate(()=>({ov:document.documentElement.scrollWidth-document.documentElement.clientWidth, hero:(document.querySelector('.o-hero')||{}).offsetHeight, band:(document.querySelector('.o-intro')||{}).offsetHeight, H:document.body.scrollHeight}));
      console.log(pre,n,sn,JSON.stringify(info));
      await pg.screenshot({path:`${pre}-${n}-${sn}.png`, fullPage: n.includes('about'), clip: n.includes('about')?undefined:{x:0,y:0,width:w,height:Math.min(h*1.6, info.H)}});
    }
    await ctx.close();
  }
  await b.close();
})();
