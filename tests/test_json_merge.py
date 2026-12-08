"""12-08 870: JSON 기록 파일 3방향 합치기(실행 상태 저장이 표지 배정 충돌로 5번 실패)."""
import json, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "site_pages"))
import json_merge as jm


def test_dict_both_add_keys():
    o = {"a": "1"}
    assert jm.merge(o, {"a": "1", "x": "main"}, {"a": "1", "y": "runner"}) == {"a": "1", "x": "main", "y": "runner"}


def test_dict_delete_and_nested():
    o = {"a": 1, "b": {"n": 1}}
    assert jm.merge(o, {"a": 1, "b": {"n": 1, "m": 2}}, {"b": {"n": 5}}) == {"b": {"n": 5, "m": 2}}


def test_list_items_done_and_added():
    o = {"items": [{"id": 1}, {"id": 2}]}
    a = {"items": [{"id": 1}, {"id": 2}, {"id": 3}]}           # main이 예약 하나 더함
    b = {"items": [{"id": 1, "done": "t"}, {"id": 2}]}         # 실행이 1번을 끝냄
    out = jm.merge(o, a, b)["items"]
    assert {"id": 1, "done": "t"} in out and {"id": 3} in out and {"id": 1} not in out and len(out) == 3


def test_real_git_rebase_resolves():
    d = tempfile.mkdtemp()
    drv = f"{sys.executable} {os.path.abspath(jm.__file__)} %O %A %B"
    run = lambda *c: subprocess.run(c, cwd=d, check=True, capture_output=True, text=True)
    run("git", "init", "-q", "-b", "main"); run("git", "config", "user.email", "t@t"); run("git", "config", "user.name", "t")
    run("git", "config", "merge.json3.driver", drv)
    open(os.path.join(d, ".gitattributes"), "w").write("f.json merge=json3\n")
    w = lambda x: json.dump(x, open(os.path.join(d, "f.json"), "w"), indent=1)
    w({"a": "1"}); run("git", "add", "-A"); run("git", "commit", "-qm", "o")
    run("git", "checkout", "-qb", "side"); w({"a": "1", "y": "runner"}); run("git", "commit", "-qam", "b")
    run("git", "checkout", "-q", "main"); w({"a": "1", "x": "main"}); run("git", "commit", "-qam", "a")
    run("git", "checkout", "-q", "side"); run("git", "rebase", "-q", "main")
    assert json.load(open(os.path.join(d, "f.json"))) == {"a": "1", "x": "main", "y": "runner"}
