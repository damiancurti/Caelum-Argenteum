"""Exercise release doors via normal Use and verify hub isolation, saves and two-player votes."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from math import dist
from pathlib import Path
import re
import shutil
import sys
import time
import zipfile

from check_urban_houses import inventory, ROOT, street_name

sys.path.insert(0, str(ROOT / "assets/validation_v5_18_22"))
from run_layouts import run

SOURCE = Path(__file__).with_name("urban_house_probe.zs")
SETUP = "netevent urban952_seed"
USE = "+use; wait 4; -use"
POSITION = re.compile(r"^URBAN952 POS (\w+) (\d+) (\d+) (\d+) (\d+) ([-.\d]+) ([-.\d]+)$", re.M)
PLAYER_TYPES = (1, 2, 3, 4, 4001, 4002, 4003, 4004)


def at(sheet, unit, inside=False):
    return f"{sheet} {unit} {int(inside)}"


def aim(sheet, unit, inside=False):
    return "netevent urban952_aim " + at(sheet, unit, inside)


def arrived(sheet, unit, inside=False):
    return "netevent urban952_arrival " + at(sheet, unit, inside)


def schedule(events):
    last = 0
    parts = []
    for tic, command in events:
        if tic <= last:
            raise ValueError("Commands must have strictly increasing tics")
        parts.extend((f"wait {tic-last}", command))
        last = tic + (4 if command == USE else 0)
    return "; ".join(parts)


def verify(log, arrivals, locations, labels, players):
    checks = [line for line in log.splitlines() if line.startswith("URBAN952")]
    passed = [line.split(" map=")[0].removeprefix("URBAN952 PASS ") for line in checks]
    for label, count in labels.items():
        if passed.count(label) != count:
            raise ValueError(f"Expected {count} {label!r} checks. Observed {checks}")
    if any(line.startswith("URBAN952 FAIL") for line in checks):
        raise ValueError(f"Native house check failed: {checks}")
    positions = []
    for name, sheet, unit, inside, slot, x, y in POSITION.findall(log):
        sheet, unit, inside, slot = map(int, (sheet, unit, inside, slot))
        expected = locations[sheet][unit][inside][PLAYER_TYPES[slot]]
        actual = (float(x), float(y))
        if dist(actual, expected) > 5.0:
            raise ValueError(f"{name} player {slot} arrived at {actual}, expected {expected}")
        positions.append((sheet, unit, inside, slot))
    order = [(s, u, k, player) for s, u, k in arrivals for player in range(players)]
    if positions != order:
        raise ValueError(f"Incomplete arrival sequence: {positions}, expected {order}")
    return checks


def solo(game, fixture, out, homes, sheet, first, second):
    fresh = out / "fresh"
    entry = ["+map", street_name(sheet)]
    commands = schedule([(100, SETUP), (110, aim(sheet, first)), (120, USE),
                         (290, arrived(sheet, first, True)), (300, "netevent urban952_mark"),
                         (310, "save checkpoint"), (345, "quit")])
    log = run(game, fresh, entry, commands, [fixture], timeout=240)
    result = {"fresh": verify(log, [(sheet, first, 1)], homes,
                              {"arrival":1, "aim":1, "filled footprint and finite roof":1,
                               "mark independent state":1}, 1)}
    slot = fresh / "checkpoint.zds"
    with zipfile.ZipFile(slot) as z:
        visited = {name[:-9].upper() for name in z.namelist() if name.lower().endswith(".map.json")}
        if not {street_name(sheet), f"UH{sheet:02}{first:03}"} <= visited:
            raise ValueError(f"Saved hub lacks visited maps: {visited}")
    reload = out / "reload"
    reload.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(slot, reload / "checkpoint.zds")
    events = [(55, "netevent urban952_count 1"), (70, aim(sheet, first, True)), (80, USE),
              (240, arrived(sheet, first)), (255, aim(sheet, second)), (265, USE),
              (425, arrived(sheet, second, True)), (435, "netevent urban952_count 0"),
              (450, aim(sheet, second, True)), (460, USE), (620, arrived(sheet, second)),
              (635, aim(sheet, first)), (645, USE), (805, arrived(sheet, first, True)),
              (815, "netevent urban952_count 1"), (830, "quit")]
    log = run(game, reload, ["-loadgame", "checkpoint.zds"], schedule(events), [fixture], timeout=300)
    result["reload"] = verify(log, [(sheet,first,0),(sheet,second,1),(sheet,second,0),(sheet,first,1)],
                              homes, {"arrival":4,"aim":4,"independent state":3,
                                      "filled footprint and finite roof":2}, 1)
    result["saved_maps"] = sorted(visited)
    return result


def cooperative(game, fixture, out, homes, sheet, unit, port):
    """Host and client submit their own replies using the production vote/serial checks."""
    host = [(100, SETUP), (120, aim(sheet,unit)), (135, USE),
            (260, f"netevent urban952_cancelled {at(sheet,unit)}"),
            (280, aim(sheet,unit)), (295, USE), (390,"netevent urban952_vote 0"),
            (600, arrived(sheet,unit,True)), (620, aim(sheet,unit,True)), (635, USE),
            (730, "netevent urban952_vote 0"), (950, arrived(sheet,unit)), (985,"quit")]
    client = [(210, "netevent urban952_vote 1"), (430,"netevent urban952_vote 0"),
              (770,"netevent urban952_vote 0"), (980,"quit")]
    host_entry = ["-host","2","-port",str(port),"-netmode","0","+map",street_name(sheet)]
    client_entry = ["-join",f"127.0.0.1:{port}","-port",str(port+1)]
    completed = []
    with ThreadPoolExecutor(max_workers=2) as pool:
        for n, (events, entry) in enumerate(((host,host_entry),(client,client_entry))):
            completed.append(pool.submit(run, game, out / f"peer{n}", entry,
                                         schedule(events), [fixture], 300))
            if n == 0:
                time.sleep(1)
    return [verify(f.result(), [(sheet,unit,1),(sheet,unit,0)], homes,
                   {"cooperative response":5, "declined at origin":1, "aim":3,
                    "filled footprint and finite roof":2,"arrival":2}, 2) for f in completed]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--mode", choices=("solo","coop","all"), default="all")
    parser.add_argument("--sheet", type=int, action="append",
                        help="Solo sheet, repeatable. Defaults to core capital, expanded capital and submerged city.")
    parser.add_argument("--port", type=int, default=32952)
    parser.add_argument("--coop-sheet", type=int, action="append",
                        help="Cooperative street, repeatable. Defaults to core capital and the angled Barracas frontage.")
    args = parser.parse_args()
    game, out = args.game.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    homes = inventory(game)
    fixture = out / "checks.pk3"
    with zipfile.ZipFile(fixture, "w") as z:
        for name, data in {"ZSCRIPT":'version "4.14.2"\n'+SOURCE.read_text("utf8"),
                           "MAPINFO":'gameinfo { AddEventHandlers="UrbanHouseReview" }\n'}.items():
            z.writestr(zipfile.ZipInfo(name,(1980,1,1,0,0,0)), data)
    with game.open("rb") as stream:
        game_sha = hashlib.file_digest(stream, "sha256").hexdigest()
    result = {"game_sha256":game_sha,"runs":{}}
    report = out / "results.json"
    try:
        if args.mode in ("all","solo"):
            for sheet in args.sheet or [84,4,70]:
                units = sorted(homes[sheet])
                first = next(n for n in units if n >255) if sheet == 4 else units[0]
                second = next(n for n in units if n != first)
                result["runs"][street_name(sheet)] = solo(game, fixture, out/street_name(sheet), homes, sheet, first, second)
                report.write_text(json.dumps(result,indent=2)+"\n", encoding="utf8")
        if args.mode in ("all","coop"):
            for sheet in args.coop_sheet or [84,3]:
                unit = min(homes[sheet]); key = "cooperative_" + street_name(sheet)
                result["runs"][key] = cooperative(game,fixture,out/key,homes,sheet,unit,args.port)
    except Exception as err:
        result["error"] = str(err)
        raise
    finally:
        report.write_text(json.dumps(result,indent=2)+"\n", encoding="utf8")


if __name__ == "__main__":
    main()
