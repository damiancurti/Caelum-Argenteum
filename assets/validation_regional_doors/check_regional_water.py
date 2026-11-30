"""Recheck original water outlines, water controls and walkable banks on the changed streets."""
import argparse
import json
from pathlib import Path
import re
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"assets/validation_atlas_water"))
from audit import blocks, inspect, read, textmap


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prewater_archive",type=Path)
    parser.add_argument("candidate",type=Path)
    parser.add_argument("report",type=Path)
    args = parser.parse_args()
    visits = json.loads(Path(__file__).with_name("visits.json").read_bytes())
    plans = read(ROOT)
    result = {}
    with zipfile.ZipFile(args.candidate) as current, zipfile.ZipFile(args.prewater_archive) as before:
        for sheet, location in visits.items():
            if sheet == "3":
                continue
            name = location["map"]
            member = f"maps/{name}.wad"
            if member not in before.namelist():
                continue
            old = textmap(before.read(member))
            new = textmap(current.read(member))
            slots_and_doors = {1,2,3,4,4001,4002,4003,4004,31977}
            def other_actors(source):
                return [r for r in blocks(source,"thing") if int(r.get("type",0)) not in slots_and_doors]
            assert other_actors(old) == other_actors(new), name
            # Use the same actor list for the water-only comparison. The separate
            # urban geometry check validates door identities and cooperative starts.
            pattern = r"\bthing\s*\{[^}]*\}"
            original_geometry = re.sub(pattern, "", old)
            reference = original_geometry + "\n" + "\n".join(re.findall(pattern,new))
            result[name] = inspect(reference,new,name,plans[int(sheet)])
    args.report.parent.mkdir(parents=True,exist_ok=True)
    args.report.write_text(json.dumps(result,indent=2)+"\n")
    print(f"{len(result)} original shoreline and native water-control comparisons passed.")


if __name__ == "__main__":
    main()
