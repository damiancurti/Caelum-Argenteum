"""Build only ordinary water maps into a private candidate, with their atlas manifest."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import zipfile


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "assets/generators"))
sys.path.insert(0, str(ROOT / "build/atlas-lib"))
from generate_atlas_layouts import FIELD_DATA, FOREST, compile_map, destinations, features, lump, read


def build(out, selected):
    out.mkdir(parents=True, exist_ok=True)
    plans = read(ROOT)
    catalogue = json.loads((ROOT/"assets/bestiary/CATALOGUE.json").read_bytes())["entries"]
    actors = {index: row.get("actor_class") for index, row in enumerate(catalogue, 1)}
    manifest = json.loads((ROOT/"assets/campaign/ATLAS_LAYOUTS.json").read_bytes())
    with zipfile.ZipFile(out/"water.pk3", "w") as package:
        for row in destinations(ROOT)[2:]:
            sheet = row["numero"]
            plan = plans[sheet]
            if selected and sheet not in selected:
                continue
            if sheet in FIELD_DATA["submerged_destinations"] or not any(s[0] == "water" for s in plan["shapes"]):
                continue
            name = lump(sheet)
            things, _, _ = features(plan, row, actors)
            homes = []
            data, counts = compile_map(name, plan, row["materiales"], things, FOREST.get(row["region_id"], 0), homes)
            for home, blob in homes:
                if (ROOT/f"src/maps/{home}.wad").read_bytes() != blob:
                    raise ValueError(f"Unexpected interior change in {home}")
            if b"id=238;" not in data:
                if data != (ROOT/f"src/maps/{name}.wad").read_bytes():
                    raise ValueError(f"{name}: a dry sheet changed")
                continue
            member = f"maps/{name}.wad"
            package.writestr(zipfile.ZipInfo(member, (1980,1,1,0,0,0)), data, compress_type=zipfile.ZIP_DEFLATED)
            manifest[name].update(counts, sha256=hashlib.sha256(data).hexdigest())
            print(f"{name}: {counts['sectors']} sectors", flush=True)
    (out/"ATLAS_LAYOUTS.json").write_text(json.dumps(manifest, indent=2)+"\n", encoding="utf8", newline="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--sheets", type=int, nargs="+")
    args = parser.parse_args()
    build(args.out, args.sheets)
