"""글 만들기 실패면 실행 요약에 ❌ 줄(12-02 - 846 다시 쓰기 실패가 '성공' 실행으로 끝남)."""
from ondo.checks.editlog import EditLog


def test_failed_writes_summary(tmp_path, monkeypatch):
    s = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(s))
    monkeypatch.chdir(tmp_path)
    log = EditLog("issue", "fx", "시험")
    log.data["result"]["reason"] = "글쓰기 중 오류: 503"
    log.finish(status="failed")
    assert "❌ 글 만들기 실패: 글쓰기 중 오류: 503" in s.read_text(encoding="utf-8")
    EditLog("issue", "fx", "시험2").finish(status="draft")
    assert s.read_text(encoding="utf-8").count("❌") == 1
