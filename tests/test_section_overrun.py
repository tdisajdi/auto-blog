from ondo.writing.desk import _trim_overrun


def test_trim_overrun_sections():
    h = "<h3>A</h3><p>a</p><h3>B</h3><p>b</p>"
    assert _trim_overrun(h, "섹션 2") == "<h3>A</h3><p>a</p>"
    assert _trim_overrun("<h1>T</h1><p>i</p><h3>A</h3>", "도입") == "<h1>T</h1><p>i</p>"
    assert _trim_overrun(h, "마무리") == h
    assert _trim_overrun("<h3>A</h3><p>a</p>", "섹션 1") == "<h3>A</h3><p>a</p>"
