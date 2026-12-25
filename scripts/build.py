"""Build docs/index.html from data/rows.json.

    python scripts/build.py
"""
from pathlib import Path

here = Path(__file__).parent
rows = Path("data/rows.json").read_text(encoding="utf-8").replace("</", "<\\/")
patch = Path("data/poe1/patch.txt").read_text(encoding="utf-8").strip()
page = (here / "template.html").read_text(encoding="utf-8")
page = page.replace("__DATA__", rows).replace("__PATCH__", patch)
Path("docs").mkdir(exist_ok=True)
Path("docs/index.html").write_text(page, encoding="utf-8")
print("Wrote docs/index.html")
