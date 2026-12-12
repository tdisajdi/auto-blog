"""12-12 사용자 '그렇게 해줘': ONDO 시장 체온계 페이지(주소 market-heat-index). 시안 lab/mock/heat(사용자 확인 2판)을 실제 운영으로.
python ondo/heat_page.py preview|draft|refresh|publish
- 자료: 야후 16개 지수 일봉(코스피는 야후에 빠진 날을 네이버로 보충 - ondo/boll.fill_recent). 체온 계산은 ondo/heat.py.
- 매일: ondo/board.py refresh 뒤에 함께 갱신(공개 여부 그대로). 자료가 모자라면(8개 미만·S&P/코스피 없음) 올리지 않고
  어제 페이지를 그대로 둠 → 페이지 안 작은 스크립트가 기준일이 4일 넘게 지났으면 '갱신 늦음' 표시.
- VIX 잣대는 넣지 않음(12-12): 16개 지수 모두 같은 여섯 잣대로 재야 서로 견줄 수 있음 - 미국만 다른 잣대가 되면 지도가 어긋남. 한계는 본문에 밝힘."""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SLUG, TITLE = "market-heat-index", "시장 체온계: 코스피·S&P 500은 지금 몇 도?"
EXCERPT = ("코스피·S&P 500 등 16개 지수가 최근 10년 중 얼마나 달아오르거나 식어 있는지 0~100°로 매일 잽니다. "
           "볼린저밴드 위에 체온을 칠한 온도 밴드, 세계 체온 지도, 같은 체온이었던 과거까지. 예측·권유가 아닌 현재 상태 정보입니다.")
WORLD = [("^GSPC", "S&P 500", "US"), ("^IXIC", "나스닥", "US"), ("^KS11", "코스피", "KR"), ("^KQ11", "코스닥", "KR"),
         ("^N225", "닛케이 225", "JP"), ("^TWII", "대만 가권", "TW"), ("^HSI", "항셍", "HK"), ("000001.SS", "상하이 종합", "CN"),
         ("^BSESN", "센섹스", "IN"), ("^GDAXI", "DAX", "DE"), ("^FTSE", "FTSE 100", "UK"), ("^FCHI", "CAC 40", "FR"),
         ("^STOXX50E", "유로스톡스 50", "EU"), ("^AXJO", "ASX 200", "AU"), ("^GSPTSE", "TSX", "CA"), ("^BVSP", "보베스파", "BR")]
DETAIL = {"^GSPC": "S&P 500", "^KS11": "코스피"}
D, world, avg, PAST, CHK = {}, [], 0.0, {}, ""
COL = ["#3d6dff", "#2bb3c0", "#f4c44e", "#ff8a3d", "#ec4a37"]
WORD = ["꽁꽁", "쌀쌀", "보통", "따뜻", "뜨거움"]
b = lambda t: min(4, int(t // 20))
PARTS = [("trend", "추세", "200일 평균선보다 얼마나 위·아래인가"), ("mom", "모멘텀", "석 달(60거래일) 동안 얼마나 올랐나"),
         ("band", "밴드 위치", "볼린저밴드 안에서 지금 종가의 자리"), ("rsi", "RSI", "최근 14일 오른 힘과 내린 힘의 비율"),
         ("high", "고점 거리", "52주 최고가에서 얼마나 떨어져 있나"), ("calm", "잔잔함", "20일 변동성 - 조용할수록 뜨겁게")]


def cells(v, n=10, cls="hx-c"):
    k = round(v / 100 * n)
    return f'<span class="{cls}">' + "".join(f'<i style="background:{COL[min(4, j * 5 // n)]}"></i>' if j < k else "<i></i>" for j in range(n)) + "</span>"


def thermo(t, h=230):
    """픽셀 온도계: 칸 20개 + 구슬. 채운 칸은 그 칸 높이의 온도색."""
    n, cw, x0, top = 20, 16, 22, 8
    ch = (h - 70) / n
    s = [f'<svg viewBox="0 0 60 {h}" class="hx-th" aria-hidden="true">',
         f'<rect x="{x0 - 4}" y="{top - 4}" width="{cw + 8}" height="{n * ch + 8}" class="hx-tube"/>']
    k = round(t / 100 * n)
    for j in range(n):
        y = top + (n - 1 - j) * ch
        fill = COL[min(4, j * 5 // n)] if j < max(k, 1) else "#fffdf7"
        s.append(f'<rect x="{x0}" y="{y + 1:.1f}" width="{cw}" height="{ch - 2:.1f}" fill="{fill}" class="hx-cell"/>')
    for v in (0, 20, 40, 60, 80, 100):
        y = top + n * ch * (1 - v / 100)
        s.append(f'<line x1="{x0 + cw + 5}" x2="{x0 + cw + 10}" y1="{y:.1f}" y2="{y:.1f}" class="hx-tk"/>')
    by = top + n * ch + 4
    s.append(f'<rect x="{x0 - 10}" y="{by}" width="{cw + 20}" height="{cw + 20}" fill="{COL[b(t)]}" class="hx-bulb"/>'
             f'<rect x="{x0 - 4}" y="{by + 6}" width="6" height="6" fill="#fffdf7" opacity=".7"/></svg>')
    return "".join(s)


def strip(rows, h, lab_every):
    """rows: [(날짜, 체온)] → 픽셀 줄무늬(칸마다 풍선 제목) + 아래 HTML 눈금(휴대폰에서도 글자가 작아지지 않게)."""
    n = len(rows)
    s = [f'<svg viewBox="0 0 {n} 10" class="hx-strip" style="height:{h}px" preserveAspectRatio="none" shape-rendering="crispEdges" role="img" aria-label="체온 줄무늬">']
    for i, (d, t) in enumerate(rows):
        s.append(f'<rect x="{i}" y="0" width="1.05" height="10" fill="{COL[b(t)]}"><title>{d} · {t:.0f}°</title></rect>')
    s.append("</svg>")
    ax, prev = [], None
    for i, (d, t) in enumerate(rows):
        key = lab_every(d)
        if key and key != prev and 0.03 < i / n < 0.97:
            ax.append(f'<span style="left:{i / n * 100:.2f}%">{key}</span>')
        prev = key if key else prev
    return '<div class="hx-sw">' + "".join(s) + '</div><div class="hx-axis">' + "".join(ax) + "</div>"


def say(p):
    nm = {k: n for k, n, _ in PARTS}
    hi, lo = max(p, key=p.get), min(p, key=p.get)
    if p[hi] < 50:
        return f"여섯 잣대 모두 지난 10년 중 아래쪽 절반에 있습니다. 가장 차가운 잣대는 {nm[lo]}({p[lo]:.0f})."
    if p[lo] > 50:
        return f"여섯 잣대 모두 지난 10년 중 위쪽 절반에 있습니다. 가장 뜨거운 잣대는 {nm[hi]}({p[hi]:.0f})."
    return f"잣대가 엇갈립니다: 가장 뜨거운 {nm[hi]}({p[hi]:.0f}), 가장 차가운 {nm[lo]}({p[lo]:.0f})."


def hero(t):
    w = next(x for x in D["world"] if x["t"] == t)
    tt = w["temp"]
    d5 = w["d5"]
    rows = "".join(f'<tr><td><b>{nm}</b><small>{hp}</small></td><td>{cells(w["parts"][k])}</td><td>{w["parts"][k]:.0f}</td></tr>' for k, nm, hp in PARTS)
    days = D["detail"][t]["days"]
    yr = strip([(d, v) for d, v, _ in days], 30, lambda d: f"{int(d[5:7])}월" if d[5:7] in ("01", "04", "07", "10") else None)
    return (f'<div class="hx-card"><div class="hx-head">{w["name"]}<span>HEAT · {w["date"].replace("-", ".")}</span></div><div class="hx-body">'
            f'<div class="hx-top">{thermo(tt)}<div><div class="hx-num">{tt:.1f}<small>°</small></div>'
            f'<span class="hx-chip" style="background:{COL[b(tt)]};color:{"#18202c" if b(tt) in (1, 2, 3) else "#fff"}">{WORD[b(tt)]}</span>'
            f'<p class="hx-d5">5거래일 전 {tt - d5:.1f}° → <b class="{"hx-dn" if d5 < 0 else "hx-up"}">{"▼" if d5 < 0 else "▲"} {abs(d5):.1f}°</b></p>'
            f'<p class="hx-say">{say(w["parts"])}</p></div></div>'
            f'<table class="hx-tbl">{rows}</table>'
            f'<p class="hx-cap">지난 1년, 날마다 체온</p>{yr}</div></div>')


def tile(w):
    t = w["temp"]
    return (f'<div class="hx-tile"><div class="hx-tile-h"><span>{w["cc"]}</span>{w["name"]}</div>'
            f'<div class="hx-tile-n">{t:.0f}°<em class="{"hx-dn" if w["d5"] < 0 else "hx-up"}">{"▼" if w["d5"] < 0 else "▲"}{abs(w["d5"]):.0f}</em></div>'
            f'{cells(t, 10, "hx-c hx-c2")}<div class="hx-tile-f">{WORD[b(t)]} · 20일 {w["chg20"]:+.1f}%</div></div>')


def past(name, H):
    """[(구간 아래, 위, 날 수, 평균%, 오른 비율%, 최악%, 최고%)] - 실제 운영은 collect()가 계산, 시안은 check.txt에서."""
    if PAST:
        return [tuple(r) for r in PAST[name][str(H)]]
    sec = CHK.split(f"=== {name} 체온 확인")[1].split("\n", 1)[1].split("===")[0]
    blk = sec.split(f"-- 앞으로 {H}거래일")[1].split("\n", 1)[1].split(" -- ")[0]
    rows = re.findall(r"(\d+)~\s*(\d+)° 전체\s+날\s+(\d+) 평균\s+([-\d.]+)% 오른 비율\s+([\d.]+)% 최악\s+([-\d.]+)% 최고\s+([-\d.]+)%", blk)
    return [(int(a), int(z), int(n), float(m), float(u), float(lo), float(hi)) for a, z, n, m, u, lo, hi in rows]


def past_tbl(name, t):
    out = []
    for H, lab in ((60, "석 달 뒤(60거래일)"), (250, "1년 뒤(250거래일)")):
        rs = past(name, H)
        tot = sum(r[2] for r in rs)
        allm = sum(r[2] * r[3] for r in rs) / tot
        allu = sum(r[2] * r[4] for r in rs) / tot
        me = next(r for r in rs if r[0] <= t < r[1])
        out.append(f'<tr><th colspan="3">{lab}</th></tr>'
                   f'<tr><td>오른 비율</td><td><b>{me[4]:.0f}%</b></td><td>{allu:.0f}%</td></tr>'
                   f'<tr><td>평균</td><td><b>{me[3]:+.1f}%</b></td><td>{allm:+.1f}%</td></tr>'
                   f'<tr><td>가장 나빴을 때 / 좋았을 때</td><td><b>{me[5]:.0f}% / +{me[6]:.0f}%</b></td><td>{min(r[5] for r in rs):.0f}% / +{max(r[6] for r in rs):.0f}%</td></tr>')
    b0 = b(t) * 20
    return (f'<div class="hx-card"><div class="hx-head">{name}<span>PAST · {b0}~{b0 + 20}°</span></div><div class="hx-body">'
            f'<table class="hx-tbl hx-past"><tr><td></td><td>체온 {b0}~{b0 + 20}°였던 날</td><td>모든 날</td></tr>{"".join(out)}</table></div></div>')


TIMELINE = "https://ondo99.com/market-events-timeline/"


def events():
    """세계 증시 연표(site_pages/t8_timeline.py)의 사건 번호를 그대로 - 두 페이지가 같은 번호로 이어지게."""
    try:
        sys.path.insert(0, os.path.join(ROOT, "site_pages"))
        import t8_timeline
        return [(k, e["d"], e["up"], e["ko"][0]) for k, e in enumerate(t8_timeline.EVENTS, 1)]
    except Exception:  # noqa: BLE001 - 연표를 못 읽어도 줄무늬는 그림
        return []


def history(t, name):
    m = D["detail"][t]["months"]
    sv = strip(m, 76, lambda d: d[:4] if d[:4] in ("1990", "1995", "2000", "2005", "2010", "2015", "2020", "2025") else None)
    idx = {d: i for i, (d, _) in enumerate(m)}
    marks = "".join(f'<a href="{TIMELINE}" class="hx-evm hx-r{k % 2}{" is-up" if up else ""}" style="left:{idx[d] / len(m) * 100:.1f}%" title="{nm}">{k}</a>'
                    for k, d, up, nm in events() if d in idx)
    return f'<div class="hx-hist"><p class="hx-cap">{name} · {m[0][0][:4]}년부터 달마다(그 달 평균)</p><div class="hx-ev">{marks}</div>{sv}</div>'


def ev_legend():
    ev = events()
    if not ev:
        return ""
    items = "".join(f'<li><b class="hx-evm{" is-up" if up else ""}">{k}</b>{d[:4]}.{d[5:]} {nm}</li>' for k, d, up, nm in ev if d >= "1988")
    return (f'<ol class="hx-evl">{items}</ol><p class="hx-evlink">사건마다 지수가 얼마나 떨어지고 되찾기까지 얼마나 걸렸는지는 '
            f'<a href="{TIMELINE}">세계 증시 폭락·급등 연표</a>에 같은 번호로 정리해 두었습니다.</p>')


def band_card(t, name):
    days = D["detail"][t]["days"]
    data = json.dumps({"d": [x[0] for x in days], "c": [x[2] for x in days], "t": [x[1] for x in days]}, separators=(",", ":"))
    w = next(x for x in D["world"] if x["t"] == t)
    tt = w["temp"]
    return (f'<div class="hx-card"><div class="hx-head"><span class="hx-nm">{name}<small>{SUB[t]}</small></span><span>HEAT BAND</span></div><div class="hx-body">'
            f'<div class="hx-bt"><b class="hx-bnow" style="background:{COL[b(tt)]};color:{"#18202c" if b(tt) in (1, 2, 3) else "#fff"}">오늘 {tt:.1f}° {WORD[b(tt)]}</b>'
            '<span class="hx-tabs"><button data-n="250" class="on">1년</button><button data-n="750">3년</button><button data-n="1250">5년</button></span></div>'
            f'<div class="hx-band" data-k="{t}"><script type="application/json">{data}</script></div>'
            '<p class="hx-bcap"><b>띠 색 = 그날 체온.</b> 파랄수록 최근 10년에 비해 많이 내리고 출렁이던 날, 붉을수록 많이 오르고 잔잔하던 날. 띠는 볼린저밴드(20일 평균 ± 2표준편차)입니다.</p>'
            '</div></div>')


BAND_JS = r"""<script>
(function(){
var COL=['#3d6dff','#2bb3c0','#f4c44e','#ff8a3d','#ec4a37'],WORD=['꽁꽁','쌀쌀','보통','따뜻','뜨거움'];
function bk(t){return Math.min(4,Math.floor(t/20));}
function fmt(v){return Math.round(v).toLocaleString('en-US');}
function E(n,a,p){var e=document.createElementNS('http://www.w3.org/2000/svg',n);for(var k in a)e.setAttribute(k,a[k]);if(p)p.appendChild(e);return e;}
document.querySelectorAll('.hx-band').forEach(function(box){
 var D=JSON.parse(box.querySelector('script').textContent),n=D.c.length,up=[],lo=[],mid=[];
 for(var i=0;i<n;i++){if(i<19){up.push(null);lo.push(null);mid.push(null);continue;}var w=D.c.slice(i-19,i+1),m=0,v=0;w.forEach(function(x){m+=x/20;});w.forEach(function(x){v+=(x-m)*(x-m)/20;});var sd=Math.sqrt(v);mid.push(m);up.push(m+2*sd);lo.push(m-2*sd);}
 var card=box.closest('.hx-card'),N=750,tip=document.createElement('div');tip.className='hx-tip';box.appendChild(tip);
 function draw(){
  var old=box.querySelector('svg');if(old)old.remove();
  var W=box.clientWidth,mob=W<480,H=mob?290:420,L=mob?44:54,R=mob?40:52,T=12,S=14,B=24,s0=n-N,PH=H-T-B-S-6;
  var ys=[];for(var i=s0;i<n;i++){ys.push(up[i],lo[i],D.c[i]);}
  var y0=Math.min.apply(null,ys),y1=Math.max.apply(null,ys),pd=(y1-y0)*.04;y0-=pd;y1+=pd;
  function X(i){return L+(W-L-R)*(i-s0)/(N-1);}function Y(v){return T+PH*(1-(v-y0)/(y1-y0));}
  var g=E('svg',{viewBox:'0 0 '+W+' '+H,width:W,height:H,'class':'hx-bsvg'},null);box.insertBefore(g,tip);
  var st=Math.pow(10,Math.floor(Math.log10((y1-y0)/4)));[1,2,2.5,5,10].some(function(m){if((y1-y0)/(st*m)<=5){st*=m;return true;}return false;});
  for(var v=Math.ceil(y0/st)*st;v<y1;v+=st){E('line',{x1:L,x2:W-R,y1:Y(v),y2:Y(v),'class':'hx-gl'},g);var tx=E('text',{x:L-6,y:Y(v)+4,'text-anchor':'end','class':'hx-ax'},g);tx.textContent=fmt(v);}
  if(N>300){var a0=s0;for(var i=s0+1;i<=n;i++){if(i===n||bk(D.t[i])!==bk(D.t[a0])){E('rect',{x:X(a0),y:T,width:X(Math.min(i,n-1))-X(a0)+.5,height:PH,fill:COL[bk(D.t[a0])],opacity:.15,'shape-rendering':'crispEdges'},g);a0=i;}}}
  for(var i=s0;i<n-1;i++){var c=COL[bk(D.t[i])];
   E('polygon',{points:X(i)+','+Y(up[i])+' '+(X(i+1)+.6)+','+Y(up[i+1])+' '+(X(i+1)+.6)+','+Y(lo[i+1])+' '+X(i)+','+Y(lo[i]),fill:c,'class':'hx-bq'},g);
   E('rect',{x:X(i),y:H-B-S,width:Math.max(1,X(i+1)-X(i)+.6),height:S,fill:c,'shape-rendering':'crispEdges'},g);}
  E('rect',{x:L,y:H-B-S,width:W-L-R,height:S,fill:'none',stroke:'#18202c','stroke-width':1.5},g);
  function pl(a,cls){var p=[];for(var i=s0;i<n;i++)p.push(X(i)+','+Y(a[i]));E('polyline',{points:p.join(' '),'class':cls},g);}
  pl(up,'hx-be');pl(lo,'hx-be');pl(mid,'hx-bm');pl(D.c,'hx-bl');
  var lx=X(n-1),ly=Y(D.c[n-1]);E('rect',{x:lx-4,y:ly-4,width:8,height:8,fill:COL[bk(D.t[n-1])],stroke:'#18202c','stroke-width':1.5},g);
  var bt=E('text',{x:lx+6,y:ly+4,'class':'hx-bend'},g);bt.textContent=Math.round(D.t[n-1])+'°';
  var pm='',py='';for(var i=s0;i<n;i++){var d=D.d[i],k=N>300?d.slice(0,4):d.slice(0,7);if(k!==pm){if(i>s0+N*.04){if(N>300?true:(+d.slice(5,7)%3===1)){var tx=E('text',{x:X(i),y:H-6,'text-anchor':'middle','class':'hx-ax'},g);tx.textContent=N>300?d.slice(0,4):(+d.slice(5,7))+'월';}}pm=k;}}
  var vl=E('line',{y1:T,y2:H-B,'class':'hx-vl',visibility:'hidden'},g),dot=E('rect',{width:8,height:8,'class':'hx-hd',visibility:'hidden'},g);
  function mv(ev){var r=g.getBoundingClientRect(),cx=(ev.touches?ev.touches[0].clientX:ev.clientX)-r.left,i=Math.round(s0+(cx-L)/(W-L-R)*(N-1));if(i<s0)i=s0;if(i>n-1)i=n-1;
   vl.setAttribute('x1',X(i));vl.setAttribute('x2',X(i));vl.setAttribute('visibility','visible');dot.setAttribute('x',X(i)-4);dot.setAttribute('y',Y(D.c[i])-4);dot.setAttribute('visibility','visible');
   var t=D.t[i];tip.innerHTML='<b>'+D.d[i].replace(/-/g,'.')+'</b><br>종가 '+fmt(D.c[i])+'<br><span style="background:'+COL[bk(t)]+'"></span>체온 '+t.toFixed(1)+'° '+WORD[bk(t)]+'<br><small>밴드 '+fmt(lo[i])+' ~ '+fmt(up[i])+'</small>';
   tip.style.display='block';var tw=tip.offsetWidth;tip.style.left=(X(i)+12+tw>W?X(i)-12-tw:X(i)+12)+'px';tip.style.top=(T+6)+'px';}
  g.addEventListener('mousemove',mv);g.addEventListener('touchstart',mv,{passive:true});g.addEventListener('touchmove',mv,{passive:true});
  g.addEventListener('mouseleave',function(){tip.style.display='none';vl.setAttribute('visibility','hidden');dot.setAttribute('visibility','hidden');});
 }
 card.querySelectorAll('.hx-tabs button').forEach(function(bt){bt.addEventListener('click',function(){N=Math.min(+bt.dataset.n,n-20);card.querySelectorAll('.hx-tabs button').forEach(function(x){x.classList.remove('on');});bt.classList.add('on');draw();});});
 N=Math.min(250,n-20);draw();var rw=box.clientWidth;window.addEventListener('resize',function(){if(box.clientWidth!==rw){rw=box.clientWidth;draw();}});
});
})();
</script>"""
CSS = """<style>
.hx{color:var(--o-ink)}\n.hx-g1{display:grid;gap:26px}
.hx-tag{font-family:Silkscreen,var(--o-px),monospace;font-size:12px;letter-spacing:.14em;background:var(--o-ink);color:#fffdf7;display:inline-block;padding:3px 8px}
.hx h1{font-family:Galmuri11,var(--o-sans);font-weight:700;font-size:34px;line-height:1.3;margin:12px 0 8px;letter-spacing:-.01em}
.hx-lead{font-size:16px;line-height:1.75;color:var(--o-ink-2);margin:0 0 6px;max-width:760px}
.hx-scale{display:flex;max-width:520px;margin:14px 0 26px;border:2px solid var(--o-ink)}
.hx-scale span{flex:1;text-align:center;font-size:12.5px;font-weight:700;padding:4px 0}
.hx h2{font-family:Galmuri11,var(--o-sans);font-weight:700;font-size:23px;margin:46px 0 6px}
.hx h2+p{font-size:14.5px;line-height:1.7;color:var(--o-ink-2);margin:0 0 16px}
.hx-g2{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:22px}
.hx-card{background:#fffdf7;border:2px solid var(--o-ink);box-shadow:6px 6px 0 var(--o-ink)}
.hx-head{display:flex;justify-content:space-between;align-items:center;background:var(--o-navy);color:#fffdf7;padding:8px 12px;font-weight:800;font-size:16px}
.hx-head span{font-family:Silkscreen,var(--o-px),monospace;font-size:11px;letter-spacing:.12em;font-weight:400}
.hx-body{padding:14px 16px 16px}
.hx-top{display:flex;gap:14px;align-items:center;margin-bottom:6px}
.hx-th{width:62px;flex:none}
.hx-tube{fill:#fffdf7;stroke:#18202c;stroke-width:2}.hx-cell{stroke:#18202c;stroke-width:.6}.hx-bulb{stroke:#18202c;stroke-width:2}.hx-tk{stroke:#18202c;stroke-width:1.2}
.hx-num{font-family:Galmuri11,var(--o-sans);font-weight:700;font-size:64px;line-height:1;letter-spacing:-.02em}
.hx-num small{font-size:34px;vertical-align:top}
.hx-chip{display:inline-block;margin:8px 0 0;padding:3px 10px;font-weight:800;font-size:14px;border:2px solid var(--o-ink)}
.hx-d5{font-size:13.5px;color:var(--o-ink-2);margin:8px 0 2px}
.hx-up{color:var(--o-hot)}.hx-dn{color:var(--o-cold)}
.hx-say{font-size:13.5px;line-height:1.6;margin:4px 0 0}
.hx-tbl{width:100%;border-collapse:collapse;font-size:13.5px;font-variant-numeric:tabular-nums;margin:8px 0 6px}
.hx-tbl td{padding:6px 2px;border-bottom:1px dashed var(--o-line);vertical-align:middle}
.hx-tbl td:last-child{text-align:right;font-weight:700;width:2.4em}
.hx-tbl small{display:block;font-size:12px;color:var(--o-ink-2);line-height:1.4}
.hx-c{display:inline-flex;gap:2px}.hx-c i{box-sizing:border-box;width:11px;height:11px;border:1px solid var(--o-ink);background:#fffdf7;display:block}
.hx-c2 i{width:calc((100% - 18px)/10);height:9px;flex:none}.hx-c2{display:flex;width:100%}
.hx-cap{font-size:12.5px;font-weight:700;color:var(--o-ink-2);margin:12px 0 5px}
.hx-sw{border:2px solid var(--o-ink);line-height:0}.hx-strip{width:100%;display:block}
.hx-axis{position:relative;height:18px}.hx-axis span{position:absolute;transform:translateX(-50%);font-size:11px;color:#5c6575;top:3px}
.hx-axis span:before{content:'';position:absolute;left:50%;top:-3px;height:3px;border-left:1px solid var(--o-ink)}
.hx-ax{font-size:11px;fill:#5c6575}
.hx-world{display:grid;grid-template-columns:repeat(auto-fill,minmax(168px,1fr));gap:14px}
.hx-tile{background:#fffdf7;border:2px solid var(--o-ink);padding:10px 11px 9px;box-shadow:4px 4px 0 var(--o-ink)}
.hx-tile-h{font-size:13.5px;font-weight:800;display:flex;gap:6px;align-items:center}
.hx-tile-h span{font-family:Silkscreen,var(--o-px),monospace;font-size:10px;font-weight:400;background:var(--o-ink);color:#fffdf7;padding:1px 4px}
.hx-tile-n{font-family:Galmuri11,var(--o-sans);font-weight:700;font-size:30px;margin:4px 0 6px}
.hx-tile-n em{font-family:var(--o-sans);font-style:normal;font-size:12.5px;margin-left:6px;font-weight:700}
.hx-tile-f{font-size:12px;color:var(--o-ink-2);margin-top:6px}
.hx-avg{font-size:14px;margin:0 0 14px}
.hx-hist{margin:0 0 22px}
.hx-ev{position:relative;height:26px}
.hx-evm{position:absolute;bottom:4px;transform:translateX(-50%);min-width:18px;height:18px;line-height:18px;text-align:center;font-family:Galmuri11,var(--o-sans);font-size:11px;font-weight:700;background:var(--o-cold);color:#fff;border:1.5px solid var(--o-ink);text-decoration:none;padding:0 1px;box-sizing:border-box}
.hx-evm.is-up{background:var(--o-hot)}
.hx-evl{list-style:none;margin:6px 0 0;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:6px 14px;font-size:13.5px}
.hx-evl li{display:flex;gap:8px;align-items:center}.hx-evl .hx-evm{position:static;transform:none;flex:none}
.hx-evlink{font-size:14px;margin:12px 0 0}.hx-evlink a{color:var(--o-ink);font-weight:700}
.hx-past td:nth-child(2),.hx-past td:nth-child(3){text-align:right;width:auto}
.hx-past td:nth-child(3){font-weight:400;color:var(--o-ink-2)}
.hx-past th{text-align:left;font-size:13px;padding:12px 0 2px;border-bottom:2px solid var(--o-ink)}
.hx-bt{display:flex;justify-content:space-between;align-items:center;gap:8px;margin:0 0 8px;flex-wrap:wrap}
.hx-bnow{font-size:15px;padding:4px 10px;border:2px solid var(--o-ink)}
.hx-tabs{display:flex;border:2px solid var(--o-ink)}
.hx-tabs button{font:inherit;font-size:13.5px;font-weight:700;padding:5px 12px;background:#fffdf7;border:0;cursor:pointer;color:var(--o-ink-2)}
.hx-tabs button+button{border-left:2px solid var(--o-ink)}
.hx-tabs button.on{background:var(--o-navy);color:#fffdf7}
.hx-band{position:relative}
.hx-bsvg{display:block;touch-action:pan-y}
.hx-gl{stroke:var(--o-line);stroke-dasharray:2 3}
.hx-bq{opacity:.62}
.hx-be{fill:none;stroke:var(--o-ink);stroke-width:.8;opacity:.55}
.hx-bm{fill:none;stroke:var(--o-ink-2);stroke-width:1;stroke-dasharray:4 3}
.hx-bl{fill:none;stroke:var(--o-ink);stroke-width:1.8}
.hx-bend{font-family:Galmuri11,var(--o-sans);font-weight:700;font-size:13px;fill:var(--o-ink)}
.hx-vl{stroke:var(--o-ink);stroke-width:1;stroke-dasharray:2 2}
.hx-hd{fill:var(--o-mild);stroke:var(--o-ink);stroke-width:1.5}
.hx-tip{display:none;position:absolute;z-index:3;background:#fffdf7;border:2px solid var(--o-ink);box-shadow:3px 3px 0 var(--o-ink);padding:6px 9px;font-size:12.5px;line-height:1.55;pointer-events:none;white-space:nowrap}
.hx-tip span{display:inline-block;width:9px;height:9px;border:1px solid var(--o-ink);margin-right:4px}
.hx-tip small{color:var(--o-ink-2)}
.hx-bcap{font-size:13px;line-height:1.65;color:var(--o-ink-2);margin:8px 0 0}
.hx-stale{display:none;background:var(--o-hot);color:#fff;font-size:12.5px;font-weight:700;padding:1px 7px;margin-left:4px}
.hx-how{font-size:13.5px;line-height:1.8;color:var(--o-ink-2);margin:12px 0 0;max-width:820px}
@media(max-width:520px){.hx-evm{min-width:15px;height:15px;line-height:15px;font-size:9.5px}.hx-ev{height:42px}.hx-ev .hx-r1{bottom:23px}.hx-sw .hx-strip{height:60px!important}.hx h1{font-size:26px}.hx-num{font-size:52px}.hx-world{grid-template-columns:1fr 1fr;gap:10px}.hx-tile-n{font-size:26px}.hx-ev span{font-size:10.5px}}
.hx-head .hx-nm{font-family:var(--o-sans);font-size:16px;letter-spacing:0;font-weight:800}.hx-nm small{font-weight:500;font-size:12.5px;margin-left:8px;opacity:.85}
.hx-now{border:2px solid var(--o-ink);background:#fffdf7;padding:14px 16px;margin:16px 0 0;max-width:820px;box-shadow:4px 4px 0 var(--o-ink)}
.hx-now-h,.hx-guide-h,.hx-buy-q{font-family:Galmuri11,var(--o-sans);font-weight:700;font-size:15px;margin:0 0 8px}
.hx-now ul{list-style:none;margin:0;padding:0}.hx-now li{display:flex;gap:10px;align-items:flex-start;font-size:15.5px;line-height:1.65;margin:0 0 6px}
.hx-now li b{flex:none;font-family:Galmuri11,var(--o-sans);font-size:14px;padding:1px 7px;border:2px solid var(--o-ink);margin-top:2px}
.hx-note{font-size:13.5px;color:var(--o-ink-2);margin:8px 0 0;line-height:1.6}
.hx-guide{margin:0 0 8px}.hx-guide ol{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
.hx-guide li{border:2px dashed var(--o-ink);padding:10px 12px;font-size:13.5px;line-height:1.55;background:#fffdf7}
.hx-guide svg{width:60px;height:30px;display:block;margin:0 0 6px}.hx-guide b{display:block}.hx-guide span{color:var(--o-ink-2)}
.hx-buy{border:2px solid var(--o-ink);background:#fffdf7;padding:14px 18px;margin:34px 0 0;max-width:820px;font-size:14.5px;line-height:1.75}
.hx-buy p{margin:0 0 8px}.hx-buy ul{margin:4px 0 0;padding-left:18px}.hx-buy a{color:var(--o-ink);font-weight:700}
.hx-more{border:2px solid var(--o-ink);background:#fffdf7;margin:0 0 12px}
.hx-more summary{cursor:pointer;padding:12px 14px;font-weight:800;font-size:15.5px;list-style:none}
.hx-more summary::-webkit-details-marker{display:none}.hx-more summary:before{content:'+ ';font-family:Galmuri11,monospace}
.hx-more[open] summary:before{content:'− '}.hx-more summary small{font-weight:500;color:var(--o-ink-2);font-size:12.5px;margin-left:6px}
.hx-more[open]{padding:0 14px 14px}.hx-more[open] summary{padding-left:0}
.hx-dp{font-size:14px;line-height:1.7;color:var(--o-ink-2);margin:0 0 12px}
.hx-faq{max-width:820px}.hx-fq{font-weight:800;font-size:15px;margin:16px 0 4px}.hx-faq p:not(.hx-fq){font-size:14.5px;line-height:1.75;color:var(--o-ink-2);margin:0}
@media(max-width:520px){.hx-guide ol{grid-template-columns:1fr}.hx-guide li{display:grid;grid-template-columns:60px 1fr;column-gap:10px}.hx-guide svg{grid-row:span 2;margin:0}.hx-now li{font-size:15px}.hx-scale span{font-size:10.5px;letter-spacing:-.03em;white-space:nowrap;flex:auto;padding:4px 2px}}
</style>"""
HOW = ('<p class="hx-how"><b>어떻게 재나</b> 지수마다 성격이 다른 여섯 잣대(추세·모멘텀·밴드 위치·RSI·고점 거리·잔잔함)를 '
       '각각 지난 10년(2,520거래일) 중 몇 번째 높이인지 0~100으로 바꾼 뒤 평균한 값이 체온입니다. 그날까지의 자료만 쓰고, 매일 아침 전 거래일 종가로 다시 잽니다. '
       '0~20° 꽁꽁, 20~40° 쌀쌀, 40~60° 보통, 60~80° 따뜻, 80~100° 뜨거움으로 부릅니다.</p>'
       '<p class="hx-how"><b>한계</b> 체온은 지금 상태를 지난 10년과 견준 것이지 다음 움직임을 알려 주는 신호가 아닙니다. '
       '여섯 잣대 중 다섯은 가격 흐름에서 나온 값이라 서로 겹치는 부분이 있습니다. 차가웠던 날 뒤에 오른 경우도, 더 내린 경우도 많았습니다. 배당을 뺀 지수 종가(Yahoo Finance) 기준이며 매수·매도 권유가 아닙니다.</p>')
SUB = {"^GSPC": "미국 대표 기업 500곳", "^KS11": "한국 증시 전체"}
LEVEL = ["가장 차가운 쪽", "차가운 쪽", "중간쯤", "따뜻한 쪽", "가장 뜨거운 쪽"]


def plain(t, name):
    """처음 온 사람용 한 문장(용어 없이)."""
    w = next(x for x in world if x["t"] == t)
    p, tt = w["parts"], w["temp"]
    move = "최근 석 달 많이 내렸고" if p["mom"] < 30 else "최근 석 달 많이 올랐고" if p["mom"] > 70 else "최근 석 달 큰 변화가 없고"
    shake = "크게 출렁이는 편" if p["calm"] < 30 else "조용한 편" if p["calm"] > 70 else "출렁임은 보통"
    return (f'<li><b style="background:{COL[b(tt)]};color:{"#18202c" if b(tt) in (1, 2, 3) else "#fff"}">{tt:.0f}°</b>'
            f'<span><strong>{name}</strong>({SUB[t]}){"는" if t == "^KS11" else "은"} 최근 10년 중 <strong>{LEVEL[b(tt)]}</strong>이에요. {move}, {shake}이에요.</span></li>')


def buy_box():
    t = next(w["temp"] for w in world if w["t"] == "^GSPC")
    rs = past("S&P 500", 250)
    tot = sum(r[2] for r in rs)
    allu = sum(r[2] * r[4] for r in rs) / tot
    me = next(r for r in rs if r[0] <= t < r[1])
    return ('<div class="hx-buy"><p class="hx-buy-q">Q. 체온이 낮으면 지금 사도 되나요?</p>'
            f'<p><b>이 체온계로는 알 수 없어요.</b> S&amp;P 500이 지금처럼 {me[0]}~{me[1]}°였던 날 뒤 1년 동안 오른 비율은 {me[4]:.0f}%로, '
            f'모든 날({allu:.0f}%)보다 오히려 낮았어요. 차가운 날 뒤에 더 내린 때도 많았다는 뜻이에요.</p>'
            '<p>언제 살지보다 먼저 정해 두면 좋은 것들은 아래 글에 숫자로 정리해 두었어요.</p><ul>'
            '<li><a href="https://ondo99.com/2026/11/21/lump-sum-vs-dca-actual-price-comparison/">한 번에 살까, 나눠 살까: 2021~2026년 실제 가격으로 비교</a></li>'
            '<li><a href="https://ondo99.com/2026/11/20/mdd-etf-guide/">최대 낙폭(MDD)으로 내가 버틸 수 있는 ETF 고르기</a></li>'
            '<li><a href="https://ondo99.com/2026/11/19/etf-total-expense-ratio-difference-10-years/">ETF 총보수 0.1% 차이, 10년 뒤 얼마?</a></li></ul></div>')


GUIDE = ('<div class="hx-guide"><p class="hx-guide-h">처음이세요? 그래프 보는 법</p><ol>'
         '<li><svg viewBox="0 0 60 30" aria-hidden="true"><polyline points="2,24 14,18 24,21 36,9 46,13 58,5" fill="none" stroke="#18202c" stroke-width="2.4"/></svg>'
         '<b>검은 선 = 가격</b><span>지수가 날마다 끝난 값이에요.</span></li>'
         '<li><svg viewBox="0 0 60 30" aria-hidden="true"><rect x="2" y="6" width="11" height="18" fill="#3d6dff"/><rect x="13" y="6" width="11" height="18" fill="#2bb3c0"/><rect x="24" y="6" width="11" height="18" fill="#f4c44e"/><rect x="35" y="6" width="11" height="18" fill="#ff8a3d"/><rect x="46" y="6" width="12" height="18" fill="#ec4a37"/></svg>'
         '<b>띠 색 = 그날 체온</b><span>파랑은 최근 10년 중 많이 식은 날, 빨강은 많이 달아오른 날.</span></li>'
         '<li><svg viewBox="0 0 60 30" aria-hidden="true"><polyline points="2,22 12,18 20,20" fill="none" stroke="#18202c" stroke-width="2"/><line x1="26" y1="2" x2="26" y2="28" stroke="#18202c" stroke-dasharray="2 2"/><rect x="21" y="15" width="10" height="10" fill="#f4c44e" stroke="#18202c" stroke-width="1.5"/></svg>'
         '<b>맨 오른쪽 = 오늘</b><span>손가락·마우스를 올리면 그날 값이 보여요.</span></li></ol></div>')

FAQ = ('<h2>자주 묻는 질문</h2><div class="hx-faq">'
       '<p class="hx-fq">공포탐욕지수와 무엇이 다른가요?</p><p>CNN 공포탐욕지수는 미국 시장 하나를 투자 심리 지표로 보여 줍니다. '
       '시장 체온계는 ondo가 따로 만든 것으로, 코스피를 포함한 16개 지수를 같은 방법으로 재고 그 지수 자신의 지난 10년과만 견줍니다. 두 지표는 서로 관계가 없습니다.</p>'
       '<p class="hx-fq">코스피가 과열인지 알 수 있나요?</p><p>체온이 80° 이상이면 지난 10년 중 가장 많이·조용히 올라 있던 편이라는 뜻입니다. '
       '다만 뜨거운 상태가 몇 달씩 이어진 때도 많아서, 높다고 곧 내린다는 뜻은 아닙니다.</p>'
       '<p class="hx-fq">볼린저밴드와는 어떤 관계인가요?</p><p>그래프의 띠가 볼린저밴드(20일 평균 ± 2표준편차)입니다. 체온은 밴드 안의 위치를 포함한 여섯 잣대의 평균이고, 그 값을 띠 색으로 칠했습니다.</p></div>')


STALE_JS = r"""<script>
(function(){var el=document.querySelector('.hx-stale');if(!el)return;var d=new Date(el.getAttribute('data-d')+'T00:00:00');
if((Date.now()-d.getTime())/864e5>4){el.style.display='inline-block';}})();
</script>"""


def render(data, past=None, chk="", standalone=False, theme_css=""):
    """data: {world, detail} · past: {이름: {"60": rows, "250": rows}} → 페이지 HTML.
    standalone=True는 시안(제목 h1·사이트 CSS 포함), False는 워드프레스 본문(제목은 테마가 h1으로 찍음)."""
    global D, world, avg, PAST, CHK
    D, PAST, CHK = data, past or {}, chk
    world = sorted(D["world"], key=lambda w: -w["temp"])
    avg = sum(w["temp"] for w in world) / len(world)
    scale = "".join(f'<span style="background:{c};color:{"#18202c" if i in (1, 2, 3) else "#fff"}">{WORD[i]} {i * 20}~{i * 20 + 20}°</span>' for i, c in enumerate(COL))
    d0 = next(w["date"] for w in D["world"] if w["t"] == "^GSPC")
    pre = ('<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
           f'<title>{TITLE.replace("&", "&amp;")} - ondo99</title><style>{theme_css}</style>') if standalone else ""
    h1 = f'<h1>{TITLE.replace("&", "&amp;")}</h1>' if standalone else ""
    if standalone:
        pre += '<body><main style="max-width:1200px;margin:0 auto;padding:28px 24px 40px;box-sizing:border-box">'
    return (pre + ('' if standalone else '<!-- wp:html -->\n') + CSS + '<div class="hx" id="ondo-heat">'
        '<span class="hx-tag">ONDO HEAT INDEX</span>' + h1 +
        f'<p class="hx-lead">공포·탐욕 같은 기분 대신, 지수가 최근 10년 중 얼마나 달아오르거나 식어 있는지를 0~100°로 잽니다. '
        f'{d0[:4]}년 {int(d0[5:7])}월 {int(d0[8:])}일 종가 기준, 매일 아침 갱신. <span class="hx-stale" data-d="{d0}">갱신 늦음 - 자료가 들어오는 대로 다시 잽니다</span></p>'
        '<div class="hx-now"><p class="hx-now-h">오늘 한 줄</p><ul>' + plain("^KS11", "코스피") + plain("^GSPC", "S&amp;P 500") + '</ul>'
        '<p class="hx-note">좋다·나쁘다가 아니라 <b>지금 상태</b>를 잰 거예요. 앞으로 오를지 내릴지 알려 주는 신호는 아닙니다.</p></div>'
        f'<div class="hx-scale">{scale}</div>'
        + GUIDE +
        '<h2>온도 밴드: 가격 위에 체온을 칠한 그래프</h2>'
        '<div class="hx-g1">' + band_card("^KS11", "코스피") + band_card("^GSPC", "S&amp;P 500") + '</div>'
        f'<h2>세계 체온 지도</h2><p>{len(world)}개 주요 지수의 오늘 체온. 뜨거운 곳부터.</p>'
        f'<p class="hx-avg">{len(world)}개 평균 <b>{avg:.0f}°</b> · 뜨거움 {sum(w["temp"] >= 80 for w in world)}곳 · 꽁꽁 {sum(w["temp"] < 20 for w in world)}곳</p>'
        '<div class="hx-world">' + "".join(tile(w) for w in world) + '</div>'
        + '<h2>체온 줄무늬와 큰 사건: 지난 30여 년</h2><p>한 줄이 한 달입니다. 큰 하락장마다 파란 띠가, 긴 상승장마다 붉은 띠가 이어집니다. 네모 숫자는 연표의 사건 번호(빨강 = 오른 사건, 파랑 = 내린 사건).</p>'
        + history("^GSPC", "S&amp;P 500") + history("^KS11", "코스피") + ev_legend()
        + buy_box() +
        '<h2>더 자세히</h2>'
        '<details class="hx-more"><summary>오늘 체온은 무엇으로 쟀나요? <small>여섯 잣대별 점수</small></summary>'
        '<p class="hx-dp">체온은 성격이 다른 여섯 잣대의 평균입니다. 잣대마다 지난 10년 중 몇 번째 높이인지 0~100으로 바꿨습니다.</p>'
        '<div class="hx-g2">' + hero("^KS11") + hero("^GSPC") + '</div></details>'

        '<details class="hx-more"><summary>지금과 같은 체온이었던 과거에는? <small>석 달 뒤·1년 뒤</small></summary>'
        '<p class="hx-dp">오늘과 같은 체온 구간이었던 날들 뒤에 지수가 어떻게 움직였는지, 모든 날과 나란히.</p>'
        '<div class="hx-g2">' + past_tbl("코스피", next(w["temp"] for w in world if w["t"] == "^KS11"))
        + past_tbl("S&P 500", next(w["temp"] for w in world if w["t"] == "^GSPC")) + '</div></details>'
        '<details class="hx-more"><summary>어떻게 재나요, 한계는? <small>방법·자료</small></summary>' + HOW + '</details>'
        + FAQ + BAND_JS + STALE_JS + '</div>' + ('' if standalone else '\n<!-- /wp:html -->'))


def collect():
    """야후(+코스피 네이버 보충) → {world, detail}, past."""
    import numpy as np
    import yfinance as yf

    from ondo.boll import fill_recent
    from ondo.heat import PARTS as HP
    from ondo.heat import temps
    out, past = {"world": [], "detail": {}}, {}
    for t, name, cc in WORLD:
        try:
            h = fill_recent(t, yf.Ticker(t).history(period="max"))
            h = h[h["Close"].notna()]
            h = h[h.index >= "1985-01-01"]
            if len(h) < 1500:
                print(f"[heat] {name} 자료 부족 - 뺌")
                continue
        except Exception as e:  # noqa: BLE001 - 한 지수가 깨져도 나머지는 계속
            print(f"[heat] {name} 못 받음({type(e).__name__}) - 뺌")
            continue
        dates = [f"{i:%Y-%m-%d}" for i in h.index]
        c = [float(v) for v in h["Close"]]
        tt, pct = temps(c)
        last = len(c) - 1
        if np.isnan(tt[last]):
            print(f"[heat] {name} 오늘 체온 계산 안 됨 - 뺌")
            continue
        out["world"].append({"t": t, "name": name, "cc": cc, "date": dates[-1], "close": round(c[-1], 2),
                             "temp": round(float(tt[last]), 1), "d5": round(float(tt[last] - tt[last - 5]), 1),
                             "chg20": round((c[-1] / c[-21] - 1) * 100, 1),
                             "parts": {k: round(float(pct[k][last]), 0) for k, _, _ in HP}})
        print(f"[heat] {name:10} {dates[-1]} {tt[last]:5.1f}°")
        if t not in DETAIL:
            continue
        ok = ~np.isnan(tt)
        past[DETAIL[t]] = {}
        for H in (60, 250):
            rows = []
            for lo in range(0, 100, 20):
                idx = [i for i in range(len(c) - H) if ok[i] and lo <= tt[i] < lo + 20]
                if len(idx) < 20:
                    continue
                r = np.array([c[i + H] / c[i] - 1 for i in idx])
                rows.append([lo, lo + 20, len(idx), round(float(r.mean() * 100), 2), round(float((r > 0).mean() * 100), 1),
                             round(float(r.min() * 100), 1), round(float(r.max() * 100), 1)])
            past[DETAIL[t]][str(H)] = rows
        months = {}
        for i in np.where(ok)[0]:
            months.setdefault(dates[i][:7], []).append(float(tt[i]))
        out["detail"][t] = {"months": [(m, round(sum(v) / len(v), 1)) for m, v in months.items()],
                            "days": [[dates[i], round(float(tt[i]), 1), round(c[i], 2)] for i in range(len(c) - 1300, len(c))]}
    return out, past


def usable(out):
    have = {w["t"] for w in out["world"]}
    return len(out["world"]) >= 8 and all(t in have and t in out["detail"] for t in DETAIL)


def check():
    """올린 페이지를 API로 다시 받아 워드프레스가 본문을 바꿨는지 확인(비공개 초안은 화면 캡처가 안 돼서)."""
    import requests

    import blog_engine as be
    h = {"Authorization": f"Bearer {be.WP_OAUTH_TOKEN}"}
    base = f"https://public-api.wordpress.com/rest/v1.1/sites/{be.WP_SITE_ID}/posts/"
    j = requests.get(base + "slug:" + SLUG, headers=h, params={"fields": "ID,status,content,excerpt,URL"}, timeout=30).json()
    c = j.get("content") or ""
    scripts = re.findall(r"<script[^>]*>(.*?)</script>", c, re.DOTALL)
    bad = sum(x.count("<br />") + x.count("<p>") + x.count("&#038;") + x.count("&amp;&amp;") for x in scripts)
    data_ok = 0
    for x in re.findall(r'<script type="application/json">(.*?)</script>', c, re.DOTALL):
        try:
            json.loads(x)
            data_ok += 1
        except ValueError:
            pass
    print(f"[heat-check] {j.get('status')} {j.get('URL')} 길이 {len(c)} 스크립트 {len(scripts)}개 · 깨진 흔적 {bad} · 그래프 자료 읽힘 {data_ok}/2 "
          f"· 접기 {c.count('<details')} · 요약문 {'있음' if (j.get('excerpt') or '').strip() else '없음'}")
    return 0 if bad == 0 and data_ok == 2 else 1


def main(mode="preview"):
    if mode == "check":
        return check()
    out, past = collect()
    if not usable(out):
        print(f"[heat] 자료 모자람({len(out['world'])}개) - 올리지 않음(어제 페이지 그대로, 4일 넘으면 '갱신 늦음' 표시)")
        return 1
    html = render(out, past)
    with open(os.path.join(ROOT, "lab", "heat.json"), "w", encoding="utf-8") as f:
        json.dump({"data": out, "past": past}, f, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(ROOT, "lab", "heat.html"), "w", encoding="utf-8") as f:
        f.write(html)
    if mode == "preview":
        return 0
    sys.path.insert(0, os.path.join(ROOT, "site_pages"))
    import upload
    pg = {"slug": SLUG, "title": TITLE, "html": html, "excerpt": EXCERPT}
    if mode == "refresh":
        ok, msg = upload.refresh_page(pg)
    else:
        ok, msg = upload.upsert_page(pg, "publish" if mode == "publish" else "draft")
        if ok:
            ok, msg2 = upload.refresh_page(pg)     # 요약문(검색 설명)은 refresh 쪽이 넣음
            msg += " / " + msg2
    print(("✅ " if ok else "❌ ") + msg)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.path.insert(0, ROOT)
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "preview"))
