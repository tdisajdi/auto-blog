import os, sys, json, io, contextlib
from datetime import datetime
os.chdir(sys.argv[1]); sys.path.insert(0, sys.argv[1])
import etf_auto  # noqa: F401
from ondo.etf import approval as ea   # 텔레그램 승인 코드가 있는 곳(11-09 나눔)을 바꿔 끼운다
sent, edits, answers = [], [], []
ea._telegram_send_message=lambda t,*a,**k: sent.append((t,k.get("reply_to"))) or 1
ea._telegram_edit_text=lambda mid,t: edits.append((mid,t)) or True
ea._telegram_answer_callback=lambda cid,t="": answers.append(cid)
ea._load_telegram_offset=lambda:0; ea._save_telegram_offset=lambda x:None
ea._telegram_update_is_authorized=lambda u: True
ea._save_pending({"ticker":"SPY","label":"단일 분석 - SPY","reason":"r","article_type":"단일 분석","message_id":555,"sent_at":datetime.now().isoformat(),"created_at":datetime.now().isoformat()})
json.dump({"category":"energy","title_seed":"브렌트유 글","message_id":777,"sent_at":datetime.now().isoformat(),"created_at":datetime.now().isoformat(),"topic_key":"energy:BZ=F","reason":"r"},open("pending_topic.json","w"))
ea._telegram_get_updates=lambda off:[{"update_id":1,"callback_query":{"id":"A","data":"approve_topic","message":{"message_id":777}}},
                                     {"update_id":2,"callback_query":{"id":"B","data":"approve","message":{"message_id":555}}}]
buf=io.StringIO()
with contextlib.redirect_stdout(buf): ea.run_check_approval()
out=buf.getvalue(); assert "APPROVED_TOPIC:energy" in out and "APPROVED_TICKER" not in out   # 12-17: ETF 추천 버튼은 깃허브가 따로 쓰지 않음(회장이 맡김)
assert answers==["A","B"]
assert any(m==777 and "✅ 승인됨" in t for m,t in edits)
assert any("승인 확인! 두 번째 글" in t and r==777 for t,r in sent) and any("답장 없이도" in t and r==555 for t,r in sent)
assert ea._load_pending()["ticker"]=="SPY"
# 12-17 '보류'·'진행'·종목 답장: 추천 파일만 바꿈(APPROVED 없음)
for uid,txt in ((5,"보류"),):
    ea._telegram_get_updates=lambda off,t=txt,u=uid:[{"update_id":u,"message":{"message_id":900+u,"text":t}}]
    with contextlib.redirect_stdout(io.StringIO()): ea.run_check_approval()
assert ea._load_pending().get("hold") is True
ea._telegram_get_updates=lambda off:[{"update_id":6,"message":{"message_id":906,"text":"QQQ"}}]
buf=io.StringIO()
with contextlib.redirect_stdout(buf): ea.run_check_approval()
p=ea._load_pending(); assert p["ticker"]=="QQQ" and not p.get("hold") and "APPROVED_TICKER" not in buf.getvalue(), p
# 어제 추천(다른 메시지)의 approve_topic 버튼 → 오늘 추천은 승인 안 됨
json.dump({"category":"energy","title_seed":"브렌트유 글","message_id":777,"sent_at":datetime.now().isoformat(),"created_at":datetime.now().isoformat(),"topic_key":"energy:BZ=F","reason":"r"},open("pending_topic.json","w"))
edits.clear()
ea._telegram_get_updates=lambda off:[{"update_id":4,"callback_query":{"id":"D","data":"approve_topic","message":{"message_id":111}}}]
buf=io.StringIO()
with contextlib.redirect_stdout(buf): ea.run_check_approval()
assert "APPROVED_TOPIC" not in buf.getvalue() and os.path.exists("pending_topic.json") and edits[-1][0]==111
print("ack ok")
