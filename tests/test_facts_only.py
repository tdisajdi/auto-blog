"""12-02 dry:주제 - 자료만 출력하고 기록부·글쓰기 전에 멈춤(지부 제안 '쓰기 전 자료만 뽑아 대조')."""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_dry_stops_before_editlog_and_writer():
    src = (ROOT / "topic_engine.py").read_text()
    body = src[src.index("def produce_article"):]
    i, j, k = body.index('os.environ.get("FACTS_ONLY")'), body.index("log = EditLog("), body.index("write_article(")
    assert i < j < k and 'return "dry"' in body[i:j]


def test_dry_prefix_and_memo_kept():
    src = (ROOT / "etf_auto.py").read_text()
    assert 'startswith("DRY:")' in src and src.index('startswith("DRY:")') < src.index('startswith("COMPANY:")')
    assert 'exists("confirmed_topic_context.json") and not os.environ.get("FACTS_ONLY")' in src
