"""12-02: 충돌 표시(<<<<<<< ======= >>>>>>>)가 남은 채 합쳐진 일(지부 기록 IMPROVE·LESSONS) → 시험으로 막음."""
import os, re, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MARK = re.compile(r"^(<{7} |>{7} |={7}$)", re.M)


def test_no_conflict_markers():
    files = subprocess.run(["git", "ls-files", "*.py", "*.txt", "*.md", "*.json", "*.yml"], cwd=ROOT,
                           capture_output=True, text=True).stdout.split()
    bad = []
    for f in files:
        if f.startswith(("archive/", "site_backup/")):
            continue
        try:
            if MARK.search(open(os.path.join(ROOT, f), encoding="utf-8").read()):
                bad.append(f)
        except (OSError, UnicodeDecodeError):
            pass
    assert not bad, bad
