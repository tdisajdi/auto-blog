// 살아 있는 글 '최신 숫자' 칸 시안 자료. 적용 때는 깃허브 실행이 매일 만드는 JSON(글번호별)으로 바뀜.
// 'wrote' = 이 글을 쓴 날 본문·표의 숫자(873 본문 표 그대로), 'now' = 매일 갱신 자리(시안에선 ○).
window.LN_DATA = {
  post: 873, wrote: '2026-11-21', updated: '2026-12-17', status: 'ok',   // status 'stale' = 갱신 실패(숫자 감춤)
  tickers: ['VOO', 'QQQ'],
  rows: [
    {k: 'chg1y', ko: '가격 변화 1년', en: 'Price change, 1Y', now: ['+○○.○%', '+○○.○%'], wrote: [null, null], sign: 1},
    {k: 'chg5y', ko: '가격 변화 5년', en: 'Price change, 5Y', now: ['+○○.○%', '+○○.○%'], wrote: ['+58.6%', '+57.0%'], sign: 1},
    {k: 'mdd',   ko: '최대 낙폭(5년)', en: 'Max drawdown, 5Y', now: ['−○○.○○%', '−○○.○○%'], wrote: ['-25.41%', '-35.54%'], sign: -1},
    {k: 'fee',   ko: '운용보수(연)', en: 'Expense ratio', now: ['0.0○%', '0.○○%'], wrote: ['0.03%', '0.18%']},
    {k: 'aum',   ko: '순자산', en: 'Net assets', now: ['○조 ○,○○○억 달러', '○,○○○억 달러'], nowEn: ['$○.○○T', '$○○○B'], wrote: ['1조 7,357억 달러', '4,638억 달러'], wroteEn: ['$1.74T', '$464B']}
  ]
};
