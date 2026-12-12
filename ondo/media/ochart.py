"""ondo 자체 그래프(12-12 시안, 사용자 '직접 툴 만들라고 한 거 아냐'): Plotly(외부 3.6MB 스크립트) 없이 같은 모양·같은 움직임.

모양은 지금 공개 글의 Plotly + 테마 도트 손질(theme/templates/single.html 11-25 사용자 확인)과 같게:
도트 무늬 막대(빨강·파랑·노랑·청록)+잉크 테두리, 막대 끝 값(+8.9%), 종이색 바탕·점선 격자, 잉크 가로축·0선,
네모 점 선그래프, 잉크 풍선(마우스·손가락 값), 선그래프는 끌어서 확대(두 번 눌러 되돌림), 'DATA' 도트 이름표.
그리는 코드는 글 안 작은 스크립트(약 5KB) - 워드프레스가 본문 스크립트의 &를 바꾸므로 & 없이, text/plain + 실행기(T8과 같은 방식).
"""
import html
import json
import uuid

from ondo.media.charts import _series, valid

SCRIPT = r"""(function(){if(window.__ochart)return;window.__ochart=1;
var A=String.fromCharCode(38),NS='http://www.w3.org/2000/svg',INK='#18202c',LINE='#e3dccb',INK3='#5c6575',PAPER='#fffdf7',PAL=['#ec4a37','#3d6dff','#f4c44e','#2bb3c0'];
function el(n,a,p){var e=document.createElementNS(NS,n);for(var k in a)e.setAttribute(k,a[k]);if(p)p.appendChild(e);return e;}
function tw(s,f){var w=0;s=String(s);for(var k=0;k<s.length;k++)w+=s.charCodeAt(k)>255?f:f*0.6;return w;}
function dec(s){return s.split(A+'#038;').join(A).split(A+'amp;').join(A);}
function nice(lo,hi){if(hi===lo)hi=lo+1;var raw=(hi-lo)/5,m=Math.pow(10,Math.floor(Math.log10(raw))),st=[1,2,2.5,5,10].map(function(x){return x*m;}).filter(function(x){return x>=raw;})[0];
 var a=Math.floor(lo/st)*st,out=[];while(a<=hi+st*1e-3){out.push(+a.toFixed(10));a+=st;}if(out[out.length-1]<hi)out.push(+(out[out.length-1]+st).toFixed(10));return out;}
function num(v){var s=Math.abs(v)>=100?Math.round(v).toLocaleString('en-US'):(+v.toFixed(2)).toLocaleString('en-US',{maximumFractionDigits:2});return s;}
function fmt(v,u,sign){var s=(sign?(v>0?'+':''):'')+(u==='%'?(+v).toFixed(1):num(v));if(u==='$'||u==='\u20a9')return (v<0?'-':'')+u+s.replace('-','');return s+(u==='%'||u==='%p'?u:(u?' '+u:''));}
function sd(s){return /^\d{4}-\d\d/.test(s)?s.slice(2,4)+'.'+(+s.slice(5,7)):s;}
function draw(fig){var box=fig.querySelector('.o-ch-plot'),D=JSON.parse(dec(fig.querySelector('.o-ch-data').textContent)),cd=D.kind==='candle',V=null;if(cd){V=D.views[fig.__v||0];D.labels=V.labels;D.series=[];}
 var W=box.clientWidth,mob=W<520,H=mob?320:380,L=mob?44:54,R=12,T=14,B=cd?32:(mob?58:62),u=D.unit||'',S=D.series,n=D.labels.length,bar=D.kind==='bar';
 var z=fig.__z||[0,n-1],i0=z[0],i1=z[1],cnt=i1-i0+1;box.innerHTML='';
 var hid=fig.__hid||{},vals=[];S.forEach(function(s,si){if(hid[si])return;for(var i=i0;i<=i1;i++)vals.push(s.values[i]);});if(cd){for(var i=i0;i<=i1;i++){vals.push(V.l[i]);vals.push(V.h[i]);}}if(!vals.length)vals=[0];
 var lo=Math.min.apply(null,vals),hi=Math.max.apply(null,vals);if(bar||D.zero){lo=Math.min(0,lo);hi=Math.max(0,hi);}var pad=(hi-lo)*(bar?0.12:0.06);if(bar){if(hi>0)hi+=pad;if(lo<0)lo-=pad;}else{hi+=pad;lo-=lo>=0?Math.min(pad,lo):pad;}
 var tk=nice(lo,hi);lo=tk[0];hi=tk[tk.length-1];var tl=function(t){return u==='%'?num(t)+'%':fmt(t,u);},fy=mob?11:12;L=Math.max(L,Math.ceil(Math.max.apply(null,tk.map(function(t){return tw(tl(t),fy);})))+14);var pw=W-L-R,ph=H-T-B,y=function(v){return T+ph-(v-lo)/(hi-lo)*ph;},slot=pw/cnt,x=function(i){return L+slot*(i-i0+0.5);};
 var svg=el('svg',{width:W,height:H,viewBox:'0 0 '+W+' '+H,role:'img','aria-label':D.title,style:'display:block;touch-action:pan-y;font-family:inherit'},box);
 var defs=el('defs',{},svg);PAL.forEach(function(c,k){var p=el('pattern',{id:fig.id+'p'+k,width:7,height:7,patternUnits:'userSpaceOnUse'},defs);el('rect',{width:7,height:7,fill:c},p);el('circle',{cx:3.5,cy:3.5,r:1.3,fill:'rgba(255,255,255,.55)'},p);});
 el('rect',{x:L,y:T,width:pw,height:ph,fill:PAPER},svg);
 tk.forEach(function(t){var yy=y(t);el('line',{x1:L,x2:W-R,y1:yy,y2:yy,stroke:t===0?INK:LINE,'stroke-width':t===0?2:1,'stroke-dasharray':t===0?'':'1 3'},svg);
  var tx=el('text',{x:L-7,y:yy+4,'text-anchor':'end','font-size':mob?11:12,fill:INK3},svg);tx.textContent=tl(t);});
 el('line',{x1:L,x2:W-R,y1:T+ph,y2:T+ph,stroke:INK,'stroke-width':2},svg);
 var fx=mob?11:13,lw=0;for(var j=i0;j<=i1;j++)lw=Math.max(lw,tw(cd?sd(D.labels[j]):D.labels[j],fx));var every=Math.max(1,Math.ceil(cnt/(mob?6:12)),Math.ceil((lw+10)/slot));for(var i=i0;i<=i1;i++){if((i-i0)%every)continue;var t=el('text',{x:x(i),y:T+ph+18,'text-anchor':'middle','font-size':fx,fill:INK},svg);t.textContent=cd?sd(D.labels[i]):D.labels[i];}
 var vis=S.map(function(s,si){return hid[si]?0:1;}),nv=vis.reduce(function(a,b){return a+b;},0)||1,gw=slot*(1-(mob?(nv>2?0.14:0.32):0.32)),bw=gw/nv,hits=[];
 var mt=function(t){var e=el('text',{'font-size':10,'font-weight':600,x:-999,y:-999},svg);e.textContent=t;var w=e.getComputedTextLength();svg.removeChild(e);return w;};var LF=0;if(bar){var mw=0;S.forEach(function(s,si){if(hid[si])return;for(var i=i0;i<=i1;i++)mw=Math.max(mw,mt(fmt(s.values[i],u,!D.nosign)));});for(var f=mob?11:13;f>=8;f--){if(mw*f/10<=bw+8){LF=f;break;}}}
 S.forEach(function(s,si){if(hid[si])return;var c=PAL[si%4],k=S.slice(0,si).filter(function(q,qi){return !hid[qi];}).length;
  if(bar){for(var i=i0;i<=i1;i++){var v=s.values[i],bx=x(i)-gw/2+bw*k+bw*0.06,w=bw*0.88,ya=Math.min(y(0),y(v)),hh=Math.max(Math.abs(y(v)-y(0)),1);
    var r=el('rect',{x:bx,y:ya,width:w,height:hh,fill:'url(#'+fig.id+'p'+si%4+')',stroke:INK,'stroke-width':2},svg);
    var lt=fmt(v,u,!D.nosign),fs=LF;if(fs){var lb=el('text',{x:bx+w/2,y:v>=0?ya-5:ya+hh+fs+1,'text-anchor':'middle','font-size':fs,'font-weight':600,fill:INK},svg);lb.textContent=lt;}
    hits.push({x0:bx,x1:bx+w,i:i,si:si});}}
  else{var pts=[];for(var i=i0;i<=i1;i++)pts.push(x(i).toFixed(1)+','+y(s.values[i]).toFixed(1));el('polyline',{points:pts.join(' '),fill:'none',stroke:c,'stroke-width':2.5,'stroke-linejoin':'round'},svg);
   if(cnt<=40){for(var i=i0;i<=i1;i++)el('rect',{x:x(i)-3,y:y(s.values[i])-3,width:6,height:6,fill:c},svg);}}});
 if(cd){var cw=Math.max(1,slot*0.72);for(var i=i0;i<=i1;i++){var up=V.c[i]>=V.o[i],xx=x(i);el('line',{x1:xx,x2:xx,y1:y(V.h[i]),y2:y(V.l[i]),stroke:INK,'stroke-width':cw>=6?1.5:1,'shape-rendering':'crispEdges'},svg);
  el('rect',{x:xx-cw/2,y:Math.min(y(V.o[i]),y(V.c[i])),width:cw,height:Math.max(Math.abs(y(V.o[i])-y(V.c[i])),1.5),fill:cw>=7?'url(#'+fig.id+'p'+(up?0:1)+')':(up?PAL[0]:PAL[1]),stroke:cw>=4?INK:'none','stroke-width':cw>=8?1.5:1,'shape-rendering':'crispEdges'},svg);}}
 var guide=el('line',{y1:T,y2:T+ph,stroke:INK,'stroke-width':1,'stroke-dasharray':'2 2',visibility:'hidden'},svg),sel=el('rect',{y:T,height:ph,fill:'rgba(61,109,255,.12)',visibility:'hidden'},svg);
 var tip=fig.querySelector('.o-ch-tip');
 function at(ev){var b=svg.getBoundingClientRect(),p=ev.touches?ev.touches[0]:ev;return [p.clientX-b.left,p.clientY-b.top];}
 function idx(px){return Math.max(i0,Math.min(i1,i0+Math.floor((px-L)/slot)));}
 function show(ev){var q=at(ev),px=q[0];if(px<L||px>W-R){tip.style.display='none';guide.setAttribute('visibility','hidden');return;}var i=idx(px),h='';
  if(bar){var hit=hits.filter(function(o){return px>=o.x0-2;}).filter(function(o){return px<=o.x1+2;})[0];if(!hit){tip.style.display='none';return;}i=hit.i;h=html(D.labels[i]+' · '+S[hit.si].name)+'<br><b>'+fmt(S[hit.si].values[i],u,!D.nosign)+'</b>';}
  else if(cd){guide.setAttribute('x1',x(i));guide.setAttribute('x2',x(i));guide.setAttribute('visibility','visible');var w=D.words||{},ch=i>0?(V.c[i]/V.c[i-1]-1)*100:null;h='<b>'+html(D.labels[i])+'</b><br>'+html(w.o)+' '+fmt(V.o[i],u)+'<br>'+html(w.h)+' '+fmt(V.h[i],u)+'<br>'+html(w.l)+' '+fmt(V.l[i],u)+'<br><b>'+html(w.c)+' '+fmt(V.c[i],u)+'</b>'+(ch==null?'':' ('+fmt(ch,'%',true)+')');}
  else{guide.setAttribute('x1',x(i));guide.setAttribute('x2',x(i));guide.setAttribute('visibility','visible');h='<b>'+html(D.labels[i])+'</b>';S.forEach(function(s,si){if(!hid[si])h+='<br><span style="color:'+PAL[si%4]+'">■</span> '+html(s.name)+' '+fmt(s.values[i],u);});}
  tip.innerHTML=h;tip.style.display='block';var tw=tip.offsetWidth,lx=x(i)+12;if(lx+tw>W)lx=x(i)-tw-12;tip.style.left=Math.max(0,lx)+'px';tip.style.top=(box.offsetTop+Math.max(0,q[1]-tip.offsetHeight-10))+'px';}
 function html(s){var d=document.createElement('div');d.textContent=s;return d.innerHTML;}
 svg.addEventListener('mousemove',function(e){if(fig.__drag==null)show(e);else{var a=Math.min(fig.__drag,at(e)[0]),b=Math.max(fig.__drag,at(e)[0]);sel.setAttribute('x',a);sel.setAttribute('width',b-a);sel.setAttribute('visibility','visible');}});
 svg.addEventListener('mouseleave',function(){tip.style.display='none';guide.setAttribute('visibility','hidden');fig.__drag=null;sel.setAttribute('visibility','hidden');});
 svg.addEventListener('touchstart',show,{passive:true});svg.addEventListener('touchmove',show,{passive:true});
 if(!bar){svg.addEventListener('mousedown',function(e){fig.__drag=at(e)[0];tip.style.display='none';e.preventDefault();});
  svg.addEventListener('mouseup',function(e){var a=fig.__drag;fig.__drag=null;sel.setAttribute('visibility','hidden');if(a==null)return;var b=at(e)[0];if(Math.abs(b-a)<8)return;var j0=idx(Math.min(a,b)),j1=idx(Math.max(a,b));if(j1-j0>=2){fig.__z=[j0,j1];draw(fig);}});
  svg.addEventListener('dblclick',function(){fig.__z=null;draw(fig);});}
 var rs=fig.querySelector('.o-ch-reset');if(rs)rs.style.display=fig.__z?'inline-block':'none';
 var lg=fig.querySelector('.o-ch-leg');if(lg){lg.innerHTML='';if(S.length>1)S.forEach(function(s,si){var b=document.createElement('button');b.type='button';b.className='o-ch-li'+(hid[si]?' off':'');
  b.innerHTML='<i style="background:'+PAL[si%4]+'"></i>';b.appendChild(document.createTextNode(s.name));b.onclick=function(){var h=fig.__hid||{};h[si]=!h[si];fig.__hid=h;draw(fig);};lg.appendChild(b);});}
 var tb=fig.querySelector('.o-ch-tabs');if(tb){tb.innerHTML='';D.views.forEach(function(v,k){var b=document.createElement('button');b.type='button';b.className='o-ch-vb'+(k===(fig.__v||0)?' on':'');b.textContent=v.name;b.onclick=function(){fig.__v=k;fig.__z=null;draw(fig);};tb.appendChild(b);});}}
function all(){var en=/^en/i.test(document.documentElement.lang||'');[].slice.call(document.querySelectorAll('figure.o-chart')).forEach(function(f){if(en){var b=f.querySelector('.o-ch-reset'),c=f.querySelector('figcaption');if(b)b.textContent='Reset zoom';if(c)c.innerHTML=c.innerHTML.replace(' · \uc790\ub8cc: ',' · Source: ');}try{draw(f);}catch(e){}var r=f.querySelector('.o-ch-reset');if(r)r.onclick=function(){f.__z=null;draw(f);};});}
var tm;window.addEventListener('resize',function(){clearTimeout(tm);tm=setTimeout(all,150);});
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',all);else all();})();"""

RUNNER = ("<script>(function(){if(window.__ochart)return;var s=document.querySelector('script.o-ch-js');if(!s)return;var A=String.fromCharCode(38);"
          "(new Function(s.textContent.split(A+'#038;').join(A).split(A+'amp;').join(A)))();})();</script>")

STYLE = ("<style>figure.o-chart{position:relative;margin:28px 0}.o-chart .o-ch-title{font-size:15px;font-weight:600;color:#18202c;margin:2px 0 8px 2px}"
         ".o-chart .o-ch-plot{position:relative;width:100%;min-height:320px}"
         ".o-chart .o-ch-tip{display:none;position:absolute;z-index:3;pointer-events:none;background:#18202c;color:#fff;font-size:13px;line-height:1.5;padding:6px 9px;white-space:nowrap}"
         ".o-chart .o-ch-leg{display:flex;flex-wrap:wrap;gap:4px 14px;margin:4px 0 0 4px}"
         ".o-chart .o-ch-li{all:unset;cursor:pointer;font-size:13px;color:#18202c;display:inline-flex;align-items:center;gap:6px}"
         ".o-chart .o-ch-li i{display:inline-block;width:12px;height:12px;border:2px solid #18202c}.o-chart .o-ch-li.off{opacity:.35}"
         ".o-chart .o-ch-reset{display:none;all:unset;cursor:pointer;font-size:12px;font-weight:700;border:2px solid #18202c;padding:3px 9px;margin:6px 0 0 4px;background:#fffdf7}"
         ".o-chart .o-ch-tabs{display:flex;gap:6px;margin:0 0 8px 2px}"
         ".o-chart .o-ch-vb{all:unset;cursor:pointer;font-size:13px;font-weight:700;border:2px solid #18202c;padding:3px 12px;background:#fffdf7;color:#18202c}"
         ".o-chart .o-ch-vb.on{background:#18202c;color:#fff}"
         "</style>")


# 12-12 적용: 워드프레스가 본문 <style>을 지우거나 줄바꿈에 <br>을 넣을 수 있어 - 모양(CSS)은 스크립트가 머리에 넣고, 스크립트는 한 줄로
CSS = STYLE[len("<style>"):-len("</style>")]
BODY = ("(function(){if(document.getElementById('o-ch-css'))return;var t=document.createElement('style');t.id='o-ch-css';"
        "t.textContent=" + json.dumps(CSS) + ";document.head.appendChild(t);})();" + SCRIPT.replace("\n", ""))


def script_html():
    """그리는 스크립트(글에 한 번이면 됨) - text/plain 본문 + 실행기."""
    return f'<script type="text/plain" class="o-ch-js">{BODY}</script>' + RUNNER


def chart_html(spec):
    """spec(charts.plotly_html와 같은 모양) → 움직이는 자체 그래프(스크립트 포함). 모양이 맞지 않으면 빈 문자열."""
    f = figure_html(spec)
    return f + script_html() if f else ""


def figure_html(spec):
    """그래프 자리(자료 포함)만 - 스크립트는 script_html()."""
    if not valid(spec):
        return ""
    cid = "och" + uuid.uuid4().hex[:8]
    kind = spec.get("kind") or ("bar" if len(spec["labels"]) <= 6 else "line")
    data = {"title": spec.get("title", ""), "unit": spec.get("unit", ""), "kind": kind, "labels": [str(x) for x in spec["labels"]],
            "series": [{"name": str(s["name"]), "values": [float(v) for v in s["values"]]} for s in _series(spec)]}
    if spec.get("sign") is False:   # 비중·크기처럼 +/- 뜻이 없는 막대는 '+48.8%' 대신 '48.8%'(12-12)
        data["nosign"] = 1
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    title = html.escape(spec.get("title", "데이터 그래프"))
    src = html.escape(spec.get("source", ""))
    return (f'<figure class="ondo-chart o-chart" id="{cid}"><div class="o-px-tag">DATA</div>'
            f'<div class="o-ch-title">{title}</div><div class="o-ch-plot" role="img" aria-label="{title}"></div><div class="o-ch-tip"></div>'
            f'<div class="o-ch-leg"></div><button type="button" class="o-ch-reset">전체 보기</button>'
            f'<script type="application/json" class="o-ch-data">{blob}</script>'
            + (f'<figcaption style="font-size:13px;margin-top:6px;">{title} · 자료: {src}</figcaption>' if src else f'<figcaption style="font-size:13px;margin-top:6px;">{title}</figcaption>')
            + "</figure>")


WORDS_KO = {"o": "시가", "h": "고가", "l": "저가", "c": "종가"}
WORDS_EN = {"o": "Open", "h": "High", "l": "Low", "c": "Close"}


def candle_html(spec, with_script=True):
    """캔들(12-12 ETF 가격 그래프): spec = {title, unit, source, views: [{name, labels, o, h, l, c}], words}.
    월봉·주봉 같은 보기 버튼, 마우스·손가락 값(시가·고가·저가·종가·전 봉 대비), 끌어 확대. 빈 보기는 뺌."""
    views = []
    for v in spec.get("views") or []:
        k = len(v.get("labels") or [])
        if k >= 2 and all(len(v.get(f) or []) == k for f in "ohlc"):
            r = lambda a: [round(float(x), 2 if abs(float(x)) < 1000 else 0) for x in a]
            views.append({"name": str(v.get("name", "")), "labels": [str(x) for x in v["labels"]],
                          "o": r(v["o"]), "h": r(v["h"]), "l": r(v["l"]), "c": r(v["c"])})
    if not views:
        return ""
    cid = "och" + uuid.uuid4().hex[:8]
    data = {"title": spec.get("title", ""), "unit": spec.get("unit", ""), "kind": "candle", "views": views,
            "words": spec.get("words") or (WORDS_EN if spec.get("lang") == "en" else WORDS_KO)}
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    title = html.escape(spec.get("title", "가격 그래프"))
    src = html.escape(spec.get("source", ""))
    en = spec.get("lang") == "en"
    cap = (f"{title} · Source: {src}" if en else f"{title} · 자료: {src}") if src else title
    fig = (f'<figure class="ondo-chart o-chart" id="{cid}"><div class="o-px-tag">DATA</div>'
           f'<div class="o-ch-title">{title}</div><div class="o-ch-tabs"></div><div class="o-ch-plot" role="img" aria-label="{title}"></div><div class="o-ch-tip"></div>'
           f'<div class="o-ch-leg"></div><button type="button" class="o-ch-reset">{"Reset zoom" if en else "전체 보기"}</button>'
           f'<script type="application/json" class="o-ch-data">{blob}</script>'
           f'<figcaption style="font-size:13px;margin-top:6px;">{cap}</figcaption></figure>')
    return fig + (script_html() if with_script else "")
