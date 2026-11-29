"""Check paired house maps, reserved Barracas gates and every cooperative arrival."""
import argparse
from collections import Counter, defaultdict
import hashlib
from itertools import combinations
import json
from pathlib import Path
import re
import struct
import zipfile

ROOT = Path(__file__).resolve().parents[2]
MAP03_HASH = "45bfdbba591b642fd9a2c8c991cd9e9913d9e4158f3e317913efbae0d3df98da"
PLAYER_TYPES = (1, 2, 3, 4, 4001, 4002, 4003, 4004)
URBAN_SHEETS = {3, 4, 15, 27, 33, 70, 74, 84}
HUB_NAME = re.compile(r"UH(\d{2})(\d{3})")


def street_name(sheet):
    return {3: "CABARRAS", 4: "CABAPLAN", 84: "CABAIRES"}.get(sheet, f"CAAT{sheet:02}")


def textmap(wad):
    marker, count, offset = struct.unpack_from("<4sII", wad)
    if marker != b"PWAD":
        raise ValueError("Expected a PWAD")
    for index in range(count):
        pos, length, name = struct.unpack_from("<II8s", wad, offset + 16 * index)
        if name.rstrip(b"\0") == b"TEXTMAP":
            return wad[pos:pos + length].decode("utf-8")
    raise ValueError("Missing TEXTMAP")


def blocks(source, kind):
    for fields in re.findall(r"\b" + kind + r"\s*\{([^}]*)\}", source):
        yield {key.lower(): value.strip().strip('"') for key, value in
               re.findall(r"(\w+)\s*=\s*([^;]+);", fields)}


def things(source):
    result = []
    for thing in blocks(source, "thing"):
        result.append({key: int(float(thing.get(key, 0)))
                       for key in ("type", "x", "y", "angle", "arg0", "arg1", "arg2")})
    return result


def positions(rows, entry):
    starts = [r for r in rows if r["type"] in PLAYER_TYPES and r["arg0"] == entry]
    if Counter(r["type"] for r in starts) != Counter(PLAYER_TYPES):
        raise ValueError(f"Entry {entry} has {len(starts)} starts or duplicate player slots")
    result = {r["type"]: (r["x"], r["y"]) for r in starts}
    # GZDoom rejects a pair only when one axis separates the two player radii.
    # Two supported adult bodies at the maximum size tier require 42.67 MU.
    for (i, a), (j, b) in combinations(result.items(), 2):
        if max(abs(a[0]-b[0]), abs(a[1]-b[1])) < 43:
            raise ValueError(f"Cooperative slots {i} and {j} overlap at entry {entry}: {a}, {b}")
    return result


def inventory(game):
    with zipfile.ZipFile(game) as package:
        paths = {name.lower(): name for name in package.namelist()}
        maps = {Path(name).stem.upper(): paths[name] for name in paths
                if name.startswith("maps/") and name.endswith(".wad")}
        defs = "\n".join(package.read(paths[name]).decode("utf8", errors="replace")
                         for name in paths if name == "mapinfo" or name.endswith(".mapinfo"))
        editor_ids = set(re.findall(r"\b(\d+)\s*=\s*CaelumUrbanHousePortal\b", defs, re.I))
        if len(editor_ids) != 1:
            raise ValueError(f"Expected one urban house portal editor number, found {editor_ids}")
        portal_id = int(editor_ids.pop())
        modeldefs = package.read(paths["modeldef"]).decode("utf8")
        for actor in ("CaelumUrbanHousePortal", "CaelumHouseDoorVisual"):
            model = re.search(r"\bModel\s+" + actor + r"\s*\{([^}]*)\}", modeldefs, re.I)
            fields = model[1] if model else ""
            directory = re.search(r'\bPath\s+"([^"]+)"', fields, re.I)
            mesh = re.search(r'\bModel\s+0\s+"([^"]+)"', fields, re.I)
            if not directory or not mesh or not re.search(r"\bFrameIndex\s+CDLS\s+A\s+0\b", fields, re.I):
                raise ValueError(f"{actor} has no modeled door for its spawn frame")
            if (directory[1].rstrip("/") + "/" + mesh[1]).lower() not in paths:
                raise ValueError(f"{actor} door mesh is absent from the release")
        hubs = defaultdict(set)
        for name in maps:
            match = HUB_NAME.fullmatch(name)
            if match:
                sheet, unit = map(int, match.groups())
                hubs[sheet].add(unit)
        if not URBAN_SHEETS <= hubs.keys() or not any(unit > 255 for unit in hubs[4]):
            raise ValueError("Missing city, core or high-numbered Buenos Aires house")
        if hashlib.sha256(package.read(maps["MAP03"])).hexdigest() != MAP03_HASH:
            raise ValueError("The reviewed Barracas city or one of its siege gates changed")
        result = {}
        declared = {name.upper(): properties for name, properties in
                    re.findall(r"\bmap\s+(UH\d{5})\b[^{}]*\{([^}]*)\}", defs, re.I)}
        for sheet, units in sorted(hubs.items()):
            street = street_name(sheet)
            exterior = things(textmap(package.read(maps[street])))
            portals = [r for r in exterior if r["type"] == portal_id]
            identities = Counter((r["arg2"],r["arg0"],r["arg1"]) for r in portals)
            if identities != Counter((sheet, unit, 0) for unit in units):
                raise ValueError(f"{street} has duplicate, unpaired or wrongly oriented portals")
            result[sheet] = {}
            for unit in sorted(units):
                name = f"UH{sheet:02}{unit:03}"
                if not re.search(r"\bcluster\s*=\s*434\b", declared.get(name, ""), re.I):
                    raise ValueError(f"{name} missing from the campaign hub")
                inside = things(textmap(package.read(maps[name])))
                matching = [(r["arg2"], r["arg0"], r["arg1"]) for r in inside if r["type"] == portal_id]
                if matching != [(sheet, unit, 1)]:
                    raise ValueError(f"{name} lacks a unique matching return portal: {matching}")
                result[sheet][unit] = (positions(exterior, 16 + unit), positions(inside, 0))
        if set(result[84]) != set(range(4)):
            raise ValueError("Expected exactly four domestic houses in CABAIRES")
        return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    info = inventory(args.game)
    result = {"counts": {street_name(k): len(v) for k, v in info.items()},
              "paired_hubs": sum(map(len, info.values())), "map03_sha256": MAP03_HASH}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")
    print(json.dumps(result))
