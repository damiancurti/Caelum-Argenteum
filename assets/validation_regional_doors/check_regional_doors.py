"""Compare numbered urban entrances, geometry and saved interiors across two releases."""
import argparse
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import re
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "assets/validation_v5_18_29"), str(ROOT)]
from check_urban_geometry import audit
from check_urban_houses import positions, street_name, textmap, things
from atlas_save_compat import textmap_md5


def package(stack, paths):
    files = {}
    for path in paths:
        data = stack.enter_context(zipfile.ZipFile(path))
        files.update((name.lower(), (data, name)) for name in data.namelist())
    def read(name):
        archive, key = files[name.lower()]
        return archive.read(key)
    return read


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("archive", type=Path, help="Previous street geometries kept by the managed save launcher")
    parser.add_argument("report", type=Path)
    parser.add_argument("--previous-overlay", type=Path, action="append", default=[])
    parser.add_argument("--overlay", type=Path, action="append", default=[])
    args = parser.parse_args()
    policy = json.loads((ROOT / "assets/campaign/URBAN_HOUSES.json").read_bytes())
    urban = sorted(set(policy["urban_sheets"]).union(map(int, policy["residential_landmarks"])))
    portals = policy["portal_editor"]
    result = {}
    with ExitStack() as stack:
        before = package(stack, [args.previous, *args.previous_overlay])
        after = package(stack, [args.candidate, *args.overlay])
        archive = stack.enter_context(zipfile.ZipFile(args.archive))
        sums = json.loads(archive.read("checksums.json"))
        declared = {name.upper() for name in re.findall(r"\bmap\s+(UH\d{5})\b", after("caelum/data/urban_houses.mapinfo").decode(), re.I)}
        for name in ("MAP03", "CABAIRES", "CABARRAS"):
            path = "maps/" + name + ".wad"
            assert before(path) == after(path), name
        for sheet in urban:
            street = street_name(sheet)
            member = "maps/" + street + ".wad"
            old = before(member)
            new = after(member)
            def doors(wad):
                return {r["arg0"]:r for r in things(textmap(wad)) if r["type"] == portals}
            old_doors = doors(old)
            current = doors(new)
            if old == new:
                continue
            assert street in sums and sums[street] == textmap_md5(old) and archive.read(member) == old
            assert current.keys() == set(range(len(current))) and len(current) > len(old_doors)
            exterior = things(textmap(new))
            previous_exterior = things(textmap(old))
            failures = audit(textmap(new), street, portals)
            for unit, door in current.items():
                assert (door["arg1"],door["arg2"]) == (0,sheet)
                hub = f"UH{sheet:02}{unit:03}"
                path = f"maps/{hub}.wad"
                assert hub in declared
                inside = after(path)
                if unit in old_doors:
                    assert door == old_doors[unit], (street,unit)
                    native_entry = unit + policy["return_start"]
                    assert positions(previous_exterior,native_entry) == positions(exterior,native_entry), (street, native_entry)
                    assert before(path) == inside, hub
                else:
                    data = textmap(inside)
                    inverse = [r for r in things(data) if r["type"] == portals]
                    assert len(inverse) == 1 and tuple(inverse[0][f"arg{i}"] for i in range(3)) == (unit,1,sheet)
                    failures.extend(audit(data,hub,portals))
                    positions(things(data),0)
                positions(exterior,unit+policy["return_start"])
            if failures: raise ValueError(f"{street}: {failures[:12]}")
            result[street] = {"previous":len(old_doors), "current":len(current),"sha256":hashlib.sha256(new).hexdigest()}
        assert set(sums) == set(result)
    count = sum(row["current"]-row["previous"] for row in result.values())
    out = {"added_houses":count,"maps_reviewed":len(urban),"unchanged_core_maps":["MAP03","CABAIRES","CABARRAS"],
           "additional_cooperative_starts_checked":count*16,"streets":result}
    args.report.parent.mkdir(parents=True,exist_ok=True)
    args.report.write_text(json.dumps(out,indent=2)+"\n")
    print(f"{count} new house pairs across {len(result)} streets, {len(urban)} urban or residential plans reviewed.")


if __name__ == "__main__":
    main()
