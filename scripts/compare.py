"""Compare PoE 1 and PoE 2 weapon skins and pets.

An item counts as present in a game when its model files (weapons) or pet
object file (pets) exist in that game's bundles, not just its shop listing.

    python scripts/compare.py
Writes data/rows.json: [name, type, status, poe1 models, poe2 models]
"""
import collections
import json
import re
from pathlib import Path

DATA = Path("data")
MODEL_RE = re.compile(r"\.(ao|fmt|amd|sm|aoc)$", re.I)


def load(game, table):
    return json.loads((DATA / game / "tables" / f"{table}.json").read_text(encoding="utf-8"))


def models_in(row):
    """Every model path in an ItemVisualIdentity row, lowercased."""
    out = set()
    for key, value in row.items():
        for s in value if isinstance(value, list) else [value]:
            if isinstance(s, str) and MODEL_RE.search(s) and key != "AOFile" and "CurrencyOrb" not in s:
                out.add(s.lower())
    return out


def read_game(game):
    mtx = load(game, "MtxTypes")
    specific = load(game, "MtxTypeGameSpecific")
    categories = {r["Id"]: r["Name"] for r in load(game, "MicrotransactionCategory")}
    visuals = load(game, "ItemVisualIdentity")
    visuals_by_id = {r["Id"].rstrip("_"): r for r in visuals}
    paths = set((DATA / game / "paths.txt").read_text(encoding="utf-8").split("\n"))

    # Which visual each MTX uses.
    mtx_visuals = collections.defaultdict(list)
    for r in load(game, "ItemisedVisualEffect"):
        if r["Mtx"] is not None and r["VisualIdentity"] is not None:
            mtx_visuals[r["Mtx"]].append(visuals[r["VisualIdentity"]])

    weapons = {}
    for i, r in enumerate(specific):
        if categories.get(r["Category"]) != "Weapon Skin":
            continue
        t = mtx[r["Type"]]
        vis = mtx_visuals.get(i)
        if not vis:
            # Older skins: MicrotransactionX -> AddedEffectX
            key = t["Id"].split("/")[-1].replace("Microtransaction", "", 1)
            v = visuals_by_id.get("AddedEffect" + key)
            vis = [v] if v else []
        found = set().union(*map(models_in, vis)) if vis else set()
        weapons[t["Id"]] = {
            "name": t["Name"],
            "type": t["Type"] or "",
            "models": sum(1 for m in found if m in paths),
        }

    pet_key = "MtxTypeGameSpecificKey" if game == "poe1" else "MtxTypeGameSpecific"
    pets = {}
    for p in load(game, "Pet"):
        if p[pet_key] is None:
            continue
        t = mtx[specific[p[pet_key]]["Type"]]
        pets[t["Id"]] = {"name": t["Name"], "models": int(p["Id"].lower() + ".ot" in paths)}

    return weapons, pets


def kind(type_name):
    if "Shield" in type_name:
        return "Shield"
    if "Quiver" in type_name:
        return "Quiver"
    return "Weapon"


def status(n1, n2):
    if not n1:
        return "new"
    if not n2:
        return "missing"
    if n2 < n1:
        return "partial"
    return "ported"


def main():
    w1, p1 = read_game("poe1")
    w2, p2 = read_game("poe2")
    rows = []
    for old, new, is_pet in ((w1, w2, False), (p1, p2, True)):
        for key in set(old) | set(new):
            a, b = old.get(key), new.get(key)
            n1 = a["models"] if a else 0
            n2 = b["models"] if b else 0
            if not n1 and not n2:
                continue
            item = b or a
            rows.append([item["name"], "Pet" if is_pet else kind(item["type"]), status(n1, n2), n1, n2])
    rows.sort(key=lambda r: r[0].lower())
    (DATA / "rows.json").write_text(json.dumps(rows, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    counts = collections.Counter((r[1], r[2]) for r in rows)
    for (k, s), n in sorted(counts.items()):
        print(f"{k:7} {s:8} {n}")


if __name__ == "__main__":
    main()
