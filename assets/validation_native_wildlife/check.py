"""Measure neutral animals in the engine and check migration of a clean .42 save."""
import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
import hashlib
import json
from math import hypot
from pathlib import Path
import re
import runpy
import shutil
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "assets/validation_v5_18_22"))
from run_layouts import run

CAMPAIGN = ROOT / "assets/campaign"
NATIVE = json.loads((CAMPAIGN / "ATLAS_NATIVE_FAUNA.json").read_bytes())["species"]
LEGACY = json.loads((CAMPAIGN / "ATLAS_WILDLIFE.json").read_bytes())
MOON = 79
MIGRATION_SHEET = 24
TAG = "CaelumWild"


@dataclass
class Animal:
    species: str
    home_x: float
    home_y: float
    x: float
    y: float
    z: float
    height: float
    floor_gap: float
    ceiling_gap: float
    submerged: float
    water_depth: float
    radius: float
    water_level: float
    invalid: float

    def key(self):
        return self.species, self.home_x, self.home_y

    def displacement(self):
        return hypot(self.x - self.home_x, self.y - self.home_y)


def verify_animals(log, sheets):
    batches = []
    animals = []
    for line in log.splitlines():
        if line.startswith("SPECIES979 "):
            _, kind, *values = line.split()
            animals.append(Animal(kind.removeprefix(TAG), *map(float, values)))
        match = re.fullmatch(r"WILD979 CAAT(\d+) count=(\d+) revision=(\d+)", line)
        if not match:
            continue
        sheet, count, revision = map(int, match.groups())
        if len(animals) != count or len({a.key() for a in animals}) != count or revision != 2:
            raise ValueError((line, [a.key() for a in animals]))
        catalogue = {**LEGACY["species"], **NATIVE}
        expected = {k: v["group"] * LEGACY["groups_per_map"] for k, v in catalogue.items()
                    if sheet in v["sheets"]}
        if Counter(a.species for a in animals) != expected:
            raise ValueError((sheet, expected, Counter(a.species for a in animals)))
        for a in animals:
            if a.invalid or a.displacement() > a.radius + 0.02:
                raise ValueError((sheet, "neutrality or home radius", a))
            if a.species == "Caiman":
                if not (0 < a.submerged < a.height and a.water_depth >= a.submerged and a.water_level > 0):
                    raise ValueError((sheet, "body outside swimmable water", a))
            elif a.species == "Condor":
                if a.floor_gap <= a.height or a.ceiling_gap <= 0 or a.water_level:
                    raise ValueError((sheet, "unsafe flight clearance", a))
            elif a.species in NATIVE and (abs(a.floor_gap) > 1 or a.water_level):
                raise ValueError((sheet, "land animal off dry ground", a))
        batches.append((sheet, animals))
        animals = []
    if animals or [sheet for sheet, _ in batches] != sheets:
        raise ValueError(("incomplete probe", sheets, [n for n, _ in batches]))
    return batches


def id_set(animals):
    return {a.key() for a in animals}


def saved_animals(save):
    with zipfile.ZipFile(save) as archive:
        actors = json.loads(archive.read("caat24.map.json"))["objects"]
    journal = next(a["class:CaelumAtlasSite"] for a in actors
                   if a.get("classtype") == "CaelumAtlasSite" and a.get("tid") == 32000)
    ids = {}
    for actor in actors:
        if "class:CaelumAtlasWildlife" not in actor:
            continue
        home = actor["class:CaelumAtlasWildlife"]["home"]
        key = actor["classtype"].removeprefix(TAG), home.get("X", 0), home.get("Y", 0)
        if key in ids:
            raise ValueError(("duplicate saved animal", key))
        # The engine serializes this per-instance value even after the animal moves.
        ids[key] = actor.get("floatbobphase", 0)
    return journal["WildlifeRevision"], ids


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def limits(values):
    return [round(min(values), 2), round(max(values), 2)]


def field_summary(batches):
    by_kind = defaultdict(list)
    moved_between = Counter()
    selected = defaultdict(list)
    for sheet, first, second in batches:
        start = {a.key(): a for a in first}
        if set(start) != id_set(second):
            raise ValueError(("home changed", sheet))
        for a in second:
            if a.species not in NATIVE:
                continue
            before = start[a.key()]
            moved = hypot(a.x - before.x, a.y - before.y) > 1
            moved_between[a.species] += int(moved)
            selected[a.species].append(sheet)
            by_kind[a.species].append(a)
    result = {}
    for kind in NATIVE:
        values = by_kind[kind]
        if not moved_between[kind]:
            raise ValueError(("species did not roam", kind))
        result[kind] = {"sheets": sorted(set(selected[kind])), "actors": len(values),
                        "moved_between_samples": moved_between[kind],
                        "distance_from_home_units": limits([a.displacement() for a in values]),
                        "clearance_above_floor_units": limits([a.floor_gap for a in values])}
        if kind == "Caiman":
            result[kind].update(water_depth_units=limits([a.water_depth for a in values]),
                                body_below_waterline_units=limits([a.submerged for a in values]),
                                engine_water_levels=sorted({int(a.water_level) for a in values}))
        if kind == "Condor":
            result[kind]["clearance_above_body_units"] = limits([a.ceiling_gap for a in values])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("game", "previous", "folder"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--summary", type=Path, help="Optional copy of the verified build summary")
    parser.add_argument("--legacy-save", type=Path, help="Reuse an existing clean historical Iberá save")
    args = parser.parse_args()
    game, previous, out = [p.resolve() for p in (args.game, args.previous, args.folder)]
    out.mkdir(parents=True, exist_ok=True)
    probe = out / "inspect.pk3"
    with zipfile.ZipFile(probe, "w") as archive:
        archive.write(Path(__file__).with_name("habitat_probe.zs"), "ZSCRIPT")
        archive.writestr("MAPINFO", 'gameinfo { AddEventHandlers="NativeWildlifeAudit" }')
    sheets = sorted({n for info in NATIVE.values() for n in info["sheets"]}) + [MOON]
    fields = []
    for i in range(0, len(sheets), 4):
        nums = sheets[i:i + 4]
        commands = []
        for j, n in enumerate(nums):
            if j:
                commands.append(f"map CAAT{n:02}")
            # Capture after level setup and after a full maximum initial rest and walking interval.
            commands.extend(("wait 20", "netevent wildlife979", "wait 125", "netevent wildlife979", "wait 8"))
        log = run(game, out / f"group{i // 4}", ["+map", f"CAAT{nums[0]:02}"],
                  "; ".join(commands + ["quit"]), [probe], timeout=280)
        shots = verify_animals(log, [n for n in nums for _ in range(2)])
        for j in range(0, len(shots), 2):
            fields.append((shots[j][0], shots[j][1], shots[j + 1][1]))
    by_kind = field_summary(fields)

    old = out / "old"
    before = old / "before.zds"
    if args.legacy_save:
        old.mkdir(exist_ok=True)
        if args.legacy_save.resolve() != before.resolve():
            shutil.copyfile(args.legacy_save, before)
    else:
        run(previous, old, ["+map", "CAAT24"], "wait 95; save before; wait 35; quit")
    # Use the release launcher's selector so visited hub maps keep their saved geometry.
    selector = game.parent / "atlas_save_compat.py"
    if not selector.is_file():
        selector = ROOT / "atlas_save_compat.py"
    select_geometry = runpy.run_path(str(selector))["overlay_for"]
    compatibility = {}
    old_rev, old_ids = saved_animals(before)
    if old_rev != 1 or Counter(k[0] for k in old_ids) != {"Capybara": 6}:
        raise ValueError(("expected revision-one capybaras", old_rev, old_ids))

    stages = []
    for source, destination, slot in [(old, "migrate", "before"), (out / "migrate", "reload", "after")]:
        dest = out / destination
        dest.mkdir(exist_ok=True)
        shutil.copyfile(source / (slot + ".zds"), dest / (slot + ".zds"))
        commands = ["wait 105", "netevent wildlife979", "wait 6"]
        nums = [MIGRATION_SHEET]
        if destination == "migrate":
            commands.extend(("save initial", "wait 25", "changemap CAAT22", "wait 120", "netevent wildlife979",
                             "wait 5", "changemap CAAT24", "wait 110", "netevent wildlife979",
                             "wait 5", "save after", "wait 32"))
            nums.extend((22, MIGRATION_SHEET))
        saved = dest / (slot + ".zds")
        overlay = select_geometry(saved, game, out / "atlas-compatibility")
        packages = [probe]
        compatibility[destination] = []
        if overlay:
            packages.append(overlay)
            with zipfile.ZipFile(overlay) as archive:
                compatibility[destination] = sorted(archive.namelist())
        log = run(game, dest, ["-loadgame", saved.name], "; ".join(commands + ["quit"]),
                  packages, timeout=200)
        stages.extend(id_set(values) for n, values in verify_animals(log, nums) if n == MIGRATION_SHEET)
    initial_rev, initial = saved_animals(out / "migrate/initial.zds")
    final_rev, final = saved_animals(out / "migrate/after.zds")
    if (initial_rev, final_rev) != (2, 2) or any(initial.get(k) != v for k, v in old_ids.items()):
        raise ValueError(("original instances lost on migration", old_ids, initial))
    if final != initial:
        raise ValueError("Per-instance phase changed on hub return")
    if any(keys != set(initial) for keys in [*stages, set(final)]):
        raise ValueError("Animals duplicated or lost after migration, hub return or reload")
    summary = {"engine": "GZDoom 4.14.2", "game_sha256": digest(game),
               "previous_sha256": digest(previous), "atlas_sheets_tested": len(sheets) - 1,
               "moon": {"sheet": MOON, "ambient_animals": len(fields[-1][2])},
               "native_actors": sum(row["actors"] for row in by_kind.values()),
               "neutrality_or_habitat_failures": 0, "species": by_kind,
               "migration_CAAT24": {"clean_old_save_revision": old_rev, "old_capybaras": len(old_ids),
                                    "historical_save_sha256": digest(before), "visited_geometry_overlays": compatibility,
                                    "original_home_and_instance_phase_preserved_on_load": len(old_ids),
                                    "migrated_revision": initial_rev, "migrated_population": len(initial),
                                    "after_CAAT22_and_return": len(stages[1]),
                                    "per_instance_phase_preserved_on_hub_return": len(final),
                                    "after_reload": len(stages[2]),
                                    "duplicate_or_missing_homes": 0}}
    content = json.dumps(summary, ensure_ascii=False, indent=2) + "\n"
    (out / "results.json").write_text(content, encoding="utf8")
    if args.summary:
        args.summary.write_text(content, encoding="utf8")
    print(content)


if __name__ == "__main__":
    main()
