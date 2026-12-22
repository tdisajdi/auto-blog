"""규칙 장치(.claude/hooks)가 11-25 실제 상황에서 맞게 반응하는지."""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOKS = os.path.join(ROOT, ".claude", "hooks")
sys.path.insert(0, HOOKS)
from thinking_check import needs_debate  # noqa: E402


def _design(prompt):
    r = subprocess.run([sys.executable, os.path.join(HOOKS, "design_rules.py")], input=json.dumps({"prompt": prompt}),
                       capture_output=True, text=True, env={**os.environ, "CLAUDE_PROJECT_DIR": ROOT})
    return r.stdout


def test_design_hook_topics():
    out = _design("표 뭔가 좀 에매하고, 이 그래프도 픽셀컨셉에 귀여운 느낌")
    assert "움직이는 그래프" in out and "[순서" in out
    assert _design("오늘 올라갈 글들은 뭐가있지?") == ""
    assert _design("<task-notification>background done</task-notification>") == ""
    assert "캐릭터" in _design("캐릭터를 글 중간에 넣으면?")


def test_thinking_check():
    long = "저는 이 페이지를 공개할지 정할 때 이 방법을 추천합니다. " + "독자가 숫자를 더 빨리 읽게 하려는 이유입니다. " * 25
    assert needs_debate(long)
    small = "저는 이 방법을 추천합니다. " + "독자가 숫자를 더 빨리 읽게 하려는 이유입니다. " * 25
    assert not needs_debate(small)          # 12-02 큰 결정만
    assert needs_debate(long + " 반대 측: 무늬가 방해 - 확인 결과 문제 없음") == ["받는 사람", "다른 방식"]
    assert not needs_debate(long + " 반대 측: 확인 결과 문제 없음. 받는 사람: 검색자가 누름. 다른 방식: 새 글로 - 버림")
    assert not needs_debate("반영 확인했습니다. 추천안대로 올렸습니다.")


def test_merge_guard_blocks_direct_merge():
    """L33 재발 2: ship.sh를 안 거치고 바로 합치는 명령은 막고, 조회·ship.sh는 통과."""
    import json as _j
    import os as _o
    import subprocess as _s
    hook = _o.path.join(_o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))), ".claude", "hooks", "merge_guard.py")

    def rc(cmd):
        return _s.run(["python3", hook], input=_j.dumps({"tool_input": {"command": cmd}}), text=True, capture_output=True).returncode
    assert rc("gh api -X PUT repos/a/b/pulls/$n/merge -f merge_method=squash") == 2
    assert rc("gh api repos/a/b/pulls/12/ccr/auto_merge -X PUT") == 2
    assert rc("gh pr merge 12") == 2
    assert rc("gh api repos/a/b/pulls/12/merge") == 0
    assert rc("site_pages/ship.sh '제목' '본문'") == 0
    assert rc("bash site_pages/merge_pr.sh 12 abc") == 0
