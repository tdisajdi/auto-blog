"""12-12 데이터 모음 페이지(주소 data, 머리글 '데이터' 탭). 사용자 "링크뿐 아니라 잘 보이게 탭을" → 위임 "최선으로".
데이터 페이지가 늘면 ITEMS에 한 줄만 더함(10배가 돼도 메뉴는 한 칸). 매일 바뀌는 두 개는 오늘 숫자를 보여 줌(lab/heat.json).
python site_pages/data_hub.py preview|draft|publish|refresh"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SLUG, TITLE = "data", "ondo 데이터: 직접 계산해 갱신하는 시장 숫자 모음"
EXCERPT = ("시장 체온계(공포·탐욕 대신 체온), 온도판, 세계 증시 폭락·급등 연표, 세계 주식시장 지도, G20 국가부채 순위, "
           "대형주 실적·PER 비교표, 세금·계좌 숫자를 한곳에 모았습니다. 공개 자료로 직접 계산합니다.")
COL = ["#3d6dff", "#2bb3c0", "#f4c44e", "#ff8a3d", "#ec4a37"]
WORD = ["꽁꽁", "쌀쌀", "보통", "따뜻", "뜨거움"]
# (주소, 이름, 영어 이름표, 이 페이지가 답하는 질문, 갱신)
DAILY = [("market-heat-index", "시장 체온계", "HEAT", "지금 코스피·S&P 500은 과열일까, 얼어붙었을까? 16개 지수를 최근 10년과 견줘 0~100°로.", "매일 아침"),
         ("ondo-board", "온도판", "BOARD", "환율·금리·유가·금·주가지수 7개가 지난 1년 범위 중 지금 어디쯤인가.", "매일 아침")]
TABLES = [("market-events-timeline", "세계 증시 폭락·급등 연표", "블랙먼데이·금융위기·코로나 때 얼마나 떨어졌고, 되찾는 데 얼마나 걸렸나."),
          ("world-stock-markets", "세계 주식시장 지도", "나라별 시가총액은 얼마이고, 그 나라에 투자하려면 어떤 길이 있나."),
          ("g20-fiscal-temperature", "G20 국가부채 순위", "나라 빚은 GDP의 몇 %이고, 어느 나라가 빠르게 늘고 있나."),
          ("large-cap-ratio-table", "대형주 실적·PER 비교표", "미국·한국 대형주의 매출 증가율·영업이익률·PER을 같은 기준으로."),
          ("sp500-etf-compare", "S&P 500 ETF 비교표", "같은 S&P 500을 따르는 국내 상장 ETF의 총보수·거래대금·괴리율을 한 표로."),
          ("nasdaq100-etf-compare", "나스닥100 ETF 비교표", "같은 나스닥100을 따르는 국내 상장 ETF의 총보수·거래대금·괴리율을 한 표로."),
          ("us-dividend-dowjones-etf-compare", "미국 배당다우존스 ETF 비교표", "같은 미국 배당다우존스를 따르는 국내 상장 ETF의 총보수·거래대금·괴리율을 한 표로."),
          ("kospi200-etf-compare", "코스피200 ETF 비교표", "같은 코스피200을 따르는 국내 상장 ETF의 총보수·거래대금·괴리율을 한 표로."),
          ("tax-account-numbers", "세금·계좌 숫자", "해외 ETF 양도세 공제, ISA·연금계좌 한도처럼 법령 원문으로 확인한 숫자와 날짜.")]
CITE = {"large-cap-ratio-table", "sp500-etf-compare", "nasdaq100-etf-compare", "us-dividend-dowjones-etf-compare", "kospi200-etf-compare"}  # 표에 data-cite가 있는 페이지
CSS = """<style>
.dh{color:var(--o-ink)}
.dh-lead{font-size:16px;line-height:1.75;color:var(--o-ink-2);margin:0 0 26px;max-width:760px}
.dh-h{display:flex;align-items:baseline;gap:10px;margin:0 0 14px}
.dh-h h2{font-family:Galmuri11,var(--o-sans);font-weight:700;font-size:22px;margin:0}
.dh-h span{font-family:Silkscreen,var(--o-px),monospace;font-size:11px;letter-spacing:.12em;color:var(--o-ink-2)}
.dh-daily{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:22px;margin:0 0 44px}
.dh-card{display:block;background:#fffdf7;border:2px solid var(--o-ink);box-shadow:6px 6px 0 var(--o-ink);color:var(--o-ink);text-decoration:none}
.dh-card:hover{transform:translate(-2px,-2px);box-shadow:8px 8px 0 var(--o-ink)}
.dh-top{display:flex;justify-content:space-between;align-items:center;background:var(--o-navy);color:#fffdf7;padding:8px 14px}
.dh-top b{font-size:17px;font-weight:800}.dh-top span{font-family:Silkscreen,var(--o-px),monospace;font-size:11px;letter-spacing:.12em}
.dh-body{padding:14px 16px 16px}
.dh-q{font-size:14.5px;line-height:1.7;margin:0 0 12px;color:var(--o-ink-2)}
.dh-now{display:flex;gap:10px;flex-wrap:wrap;margin:0 0 10px}
.dh-now em{font-style:normal;font-weight:800;font-size:14px;padding:3px 9px;border:2px solid var(--o-ink)}
.dh-scale{display:flex;height:12px;border:2px solid var(--o-ink);margin:2px 0 12px}.dh-scale i{flex:1}
.dh-foot{display:flex;justify-content:space-between;font-size:12.5px;color:var(--o-ink-2)}
.dh-foot b{font-family:Silkscreen,var(--o-px),monospace;font-weight:400;font-size:12px;letter-spacing:.1em;color:var(--o-ink)}
.dh-list{list-style:none;margin:0;padding:0;border-top:2px solid var(--o-ink)}
.dh-list li{border-bottom:1px dashed var(--o-line)}
.dh-list li>a{display:grid;grid-template-columns:240px 1fr 24px;gap:16px;align-items:center;padding:14px 4px;color:var(--o-ink);text-decoration:none}
.dh-list li>a:hover{background:#fffdf7}
.dh-list strong{font-size:16px;font-weight:800}.dh-list span{font-size:14.5px;line-height:1.6;color:var(--o-ink-2)}
.dh-list i{font-style:normal;font-family:Galmuri11,monospace;font-weight:700;text-align:right}
.dh-note{font-size:13px;color:var(--o-ink-2);margin:22px 0 0;line-height:1.7}
@media(max-width:600px){.dh-list li>a{grid-template-columns:1fr 18px;gap:4px 10px}.dh-list span{grid-column:1}.dh-list i{grid-row:1/3;grid-column:2}}
</style>"""


def b(t):
    return min(4, int(t // 20))


def heat_now():
    try:
        with open(os.path.join(ROOT, "lab", "heat.json"), encoding="utf-8") as f:
            d = json.load(f)
        w = {x["t"]: x for x in (d.get("data") or d)["world"]}
        return [(nm, w[t]["temp"]) for t, nm in (("^KS11", "코스피"), ("^GSPC", "S&P 500")) if t in w]
    except (OSError, ValueError, KeyError):
        return []


def render():
    u = "https://ondo99.com/"
    cards = []
    for slug, name, tag, q, when in DAILY:
        if slug == "market-heat-index" and heat_now():
            now = "".join(f'<em style="background:{COL[b(t)]};color:{"#18202c" if b(t) in (1, 2, 3) else "#fff"}">{nm} {t:.0f}° {WORD[b(t)]}</em>'
                          for nm, t in heat_now())
            mid = f'<div class="dh-now">{now}</div>'
        else:
            mid = '<div class="dh-scale">' + "".join(f'<i style="background:{c}"></i>' for c in COL) + "</div>"
        cards.append(f'<a class="dh-card" href="{u}{slug}/"><div class="dh-top"><b>{name}</b><span>{tag}</span></div>'
                     f'<div class="dh-body"><p class="dh-q">{q}</p>{mid}<div class="dh-foot"><span>갱신 {when}</span><b>OPEN →</b></div></div></a>')
    # S1(12-18 사용자): 인용 줄이 있는 표 페이지만 줄 아래 작은 'CSV 내려받기 · 인용하기'(누르면 그 페이지 인용 줄에서 바로 내려받기·복사)
    cite = lambda slug: (f'<div class="dh-cite"><a href="{u}{slug}/#o-cite-csv">CSV 내려받기 ↓</a><a href="{u}{slug}/#o-cite">인용하기</a></div>'
                         if slug in CITE else "")
    rows = "".join(f'<li><a href="{u}{slug}/"><strong>{name}</strong><span>{q}</span><i>→</i></a>{cite(slug)}</li>' for slug, name, q in TABLES)
    return ('<!-- wp:html -->\n' + CSS + '<div class="dh" id="ondo-data">'
            '<p class="dh-lead">ondo가 공개된 가격·통계로 직접 계산해 정리한 숫자들입니다. 글 한 편이 하나의 질문에 답한다면, 여기 있는 페이지는 언제 와서 봐도 같은 기준으로 다시 잰 숫자를 보여 줍니다.</p>'
            '<div class="dh-h"><h2>매일 아침 바뀌는 것</h2><span>DAILY</span></div>'
            f'<div class="dh-daily">{"".join(cards)}</div>'
            '<div class="dh-h"><h2>찾아보는 표</h2><span>TABLES</span></div>'
            f'<ul class="dh-list">{rows}</ul>'
            '<p class="dh-note">모든 숫자는 정보 제공용이며 매수·매도 권유가 아닙니다. 자료 출처와 계산 방법은 각 페이지 아래에 적어 두었습니다.</p>'
            '</div>\n<!-- /wp:html -->')


def main(mode="preview", items=None):
    if mode != "preview" and not os.path.exists(os.path.join(ROOT, "lab", "heat.json")):   # 체온 숫자(따로 실행할 때)
        sys.path.insert(0, ROOT)
        from ondo import heat_page
        heat_page.main("preview")
    html = render()
    if mode == "preview":
        print(html[:300])
        return 0
    sys.path.insert(0, os.path.join(ROOT, "site_pages"))
    import upload
    pg = {"slug": SLUG, "title": TITLE, "html": html, "excerpt": EXCERPT}
    ok, msg = upload.refresh_page(pg) if mode == "refresh" else upload.upsert_page(pg, "publish" if mode == "publish" else "draft")
    if ok and mode != "refresh":
        ok, m2 = upload.refresh_page(pg)
        msg += " / " + m2
    print(("✅ " if ok else "❌ ") + msg)
    if mode == "refresh":      # 12-23 첫 화면 '직접 재는 숫자'도 같은 숫자로(실패해도 이 페이지 갱신은 그대로)
        try:
            sys.path.insert(0, ROOT)
            from site_pages import home_data
            home_data.refresh(items)
        except Exception as ex:
            print("❌ 첫 화면 자료 묶음 건너뜀:", type(ex).__name__, str(ex)[:160])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "preview"))
