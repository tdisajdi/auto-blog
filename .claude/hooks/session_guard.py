"""12-01 L29: 지부 일마다 새 세션을 만들던 실수를 코드로 막는다(규칙은 CLAUDE.md 지부 칸에 있었는데 '읽고도 틀림').
create_session은 화요일 한 주 교대(제목 'OO 지부장 (MM-DD 주)')일 때만 통과. 그 밖의 일은 그 주 상주 세션에
create_trigger(persistent_session_id + run_once_at)로 보낸다."""
import json
import re
import sys

try:
    d = json.load(sys.stdin)
except Exception:
    sys.exit(0)
title = (d.get("tool_input") or {}).get("title") or ""
if re.search(r"디자인 지부장 \(\d{2}-\d{2} 주\)|포스팅 지부장 · \d+", title):   # 12-01 사용자: 포스팅은 글 한 편 = 세션 하나
    sys.exit(0)
print("막음(L29): 지부 일마다 새 세션을 만들지 않습니다. 포스팅은 제목 'OO 포스팅 지부장 · 글번호'(앞 글 세션은 보관했는지 먼저), "
      "디자인은 상주 세션에 create_trigger(persistent_session_id)로 보내고 화요일 교대만 '디자인 지부장 (MM-DD 주)'.", file=sys.stderr)
sys.exit(2)
