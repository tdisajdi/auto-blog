"""12-12 'ONDO 시장 체온계' 시안: 그리는 코드는 ondo/heat_page.py(실제 운영과 같음). 자료는 heat.json·check.txt(깃허브 site_pages=heat).
python lab/mock/heat/build.py"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent.parent
sys.path.insert(0, str(ROOT))
from ondo import heat_page

D = json.loads((HERE / "heat.json").read_text(encoding="utf-8"))
CHK = (HERE / "check.txt").read_text(encoding="utf-8")
css = (ROOT / "theme/ondo.css").read_text(encoding="utf-8")
(HERE / "heat.html").write_text(heat_page.render(D, chk=CHK, standalone=True, theme_css=css) + "</html>", encoding="utf-8")
print("ok", os.path.basename(str(HERE)))
