"""디자인 규칙 검사가 11-25 실제 실수 3가지를 잡는지, 지금 테마는 통과하는지."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site_pages"))
import design_lint  # noqa: E402


def _probs(*lines):
    return design_lint.lint_lines(list(enumerate(lines, 1)))


def test_catches_past_mistakes():
    assert _probs("var LINE='#e3e8f2';")                                     # 차가운 회색
    assert _probs("tg.className='o-px-tag';tg.textContent='DATA · 눌러서 보기';")  # 한글 도트 글자
    assert _probs("f.parentNode.insertBefore(box,f); f.style.display='none';")  # 그래프 숨김
    assert _probs('<span class="o-px">읽기</span>')


def test_allows_good():
    assert not _probs("'plot_bgcolor':'#fffdf7', 'line':'#e3dccb', color:var(--o-hot)")
    assert not _probs('<div class="o-readtemp" title="이 글을 읽은 만큼"><span class="o-px">READ</span></div>')
    assert not _probs("tg.className='o-px-tag';tg.textContent='DATA';")
    assert not _probs("x{color:#123456} /* 색 허용: 사용자 확인 11-25 */")


def test_current_theme_passes():
    root = design_lint.ROOT
    files = [os.path.join(root, "theme", f) for f in ("ondo.css", "icons.py")] + \
        [os.path.join(root, "theme", "templates", "single.html"), os.path.join(root, "site_pages", "mascot.py")]
    assert not design_lint.run(files)


def test_static_chart_mock_blocked(tmp_path, capsys):
    """12-12: 그래프를 정지 SVG로 바꾼 시안(2번째) - 파일에 ondo-chart가 있는데 Plotly가 없으면 잡음."""
    bad = tmp_path / "m.html"
    bad.write_text('<figure class="ondo-chart"><svg viewBox="0 0 10 10"></svg></figure>', encoding="utf-8")
    good = tmp_path / "g.html"
    good.write_text('<figure class="ondo-chart"><div id="c"></div><script>Plotly.newPlot(c,[],{})</script></figure>', encoding="utf-8")
    design_lint.run([str(bad)])
    assert "움직이는 그래프(Plotly·자체 o-chart)가 아님" in capsys.readouterr().out
    design_lint.run([str(good)])
    assert "문제 0개" in capsys.readouterr().out
