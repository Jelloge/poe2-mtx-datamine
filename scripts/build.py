"""Build the results from data/rows.json:
docs/index.html (searchable page), results.csv and RESULTS.md.

    python scripts/build.py
"""
import csv
import json
from pathlib import Path

here = Path(__file__).parent
raw = Path("data/rows.json").read_text(encoding="utf-8")
rows = json.loads(raw)
patch = Path("data/poe1/patch.txt").read_text(encoding="utf-8").strip()

# Page
page = (here / "template.html").read_text(encoding="utf-8")
page = page.replace("__DATA__", raw.replace("</", "<\\/")).replace("__PATCH__", patch)
Path("docs").mkdir(exist_ok=True)
Path("docs/index.html").write_text(page, encoding="utf-8")

STATUS = {
    "missing": "Not in PoE 2",
    "partial": "Partly ported",
    "new": "New in PoE 2",
    "ported": "Ported",
}

# CSV
with open("results.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["Name", "Type", "Status", "PoE 1 models", "PoE 2 models"])
    for name, kind, status, n1, n2 in rows:
        w.writerow([name, kind, STATUS[status], n1, n2])

# Markdown
def esc(s):
    return s.replace("|", "\\|")

out = [
    "# Results",
    "",
    f"PoE 2 client compared with PoE 1 patch {patch}. Also available as [results.csv](results.csv).",
    "",
    "Models is how many model files the item has in PoE 1 → PoE 2 (for pets, 1 means the pet exists).",
    "",
]
for title, kinds in (("Weapon skins", ("Weapon", "Shield", "Quiver")), ("Pets", ("Pet",))):
    out += [f"## {title}", ""]
    for status, label in STATUS.items():
        items = [r for r in rows if r[1] in kinds and r[2] == status]
        if not items:
            continue
        out += [f"### {label} ({len(items)})", ""]
        if title == "Pets":
            out += [f"- {r[0]}" for r in items]
        else:
            out += ["| Name | Type | Models |", "|---|---|---|"]
            out += [f"| {esc(r[0])} | {r[1]} | {r[3]} → {r[4]} |" for r in items]
        out.append("")
Path("RESULTS.md").write_text("\n".join(out), encoding="utf-8")

print("Wrote docs/index.html, results.csv, RESULTS.md")
