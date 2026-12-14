"""Run a two-player clock check or create a native test save for the recovery suites."""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
import time
import zipfile

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE.parent / "validation_v5_12_5"),
    str(HERE.parent / "validation_troop_performance"),
]
import run_card_probe as fixture
import compare as native


def check_arrival(out):
    """Both saves must contain both updated clock replicas on the destination map."""
    values = []
    for index in range(2):
        folder = out / f"peer{index}"
        text = (folder / "engine.log").read_text(errors="replace")
        if "BINDING initializers=1" not in text or "AUDIT coop=1 " not in text:
            raise ValueError("Local binding or vote assertion failed")
        with zipfile.ZipFile(folder / "save00.zds") as archive:
            if json.loads(archive.read("info.json"))["Current Map"] != "MAP03":
                raise ValueError("Cooperative trip did not reach the destination")
            level = json.loads(archive.read("map03.map.json"))
            clocks = [
                obj["class:CaelumWorldClock"]
                for obj in level["objects"]
                if obj["classtype"] == "CaelumWorldClock"
            ]
            if len(clocks) != 2:
                raise ValueError("Expected two arrival clocks")
            values.extend(
                (clock["CompletedDays"], clock["DayTics"]) for clock in clocks
            )
    if len(set(values)) != 1:
        raise ValueError("Mismatched clock replicas at arrival")
    print("Saved MAP03 clocks", values)


def run(game, out, port, save):
    if native.active_engines():
        raise RuntimeError("Wait until other native tests have finished")
    out.mkdir(parents=True, exist_ok=False)
    geometry = out / "geometry.pk3"
    fixture.fixture(geometry, 2, owned_surfaces=True)
    handler = "CA434ProfileProbe" if save else "Audit1036Travel"
    script = (
        HERE.parent / "validation_v5_12_6/profile_probe.zs"
        if save
        else HERE / "travel.zs"
    )
    with (
        zipfile.ZipFile(geometry) as old,
        native.FixtureArchive(out / "checks.pk3", "w") as archive,
    ):
        room = old.read("maps/MAP03.wad")
        archive.writestr("maps/MAP03.wad", room)
        if not save:
            archive.writestr("maps/MAP02.wad", room.replace(b"MAP03", b"MAP02", 1))
        archive.writestr("MAPINFO", 'gameinfo { AddEventHandlers="' + handler + '" }')
        archive.writestr("ZSCRIPT", b'version "4.14.2"\n' + script.read_bytes())

    def peer(index):
        folder = out / f"peer{index}"
        folder.mkdir()
        log = folder / "engine.log"
        config = native.CONFIG.replace("vid_maxfps=0", "vid_maxfps=60")
        (folder / "native.ini").write_text(
            config.replace("snd_mastervolume=0", "snd_mastervolume=0.05")
        )
        (folder / "run.cfg").write_text(f"wait {420 + (2 - index) * 35}; quit\n")
        network = (
            ["-host", "2", "-port", str(port), "-netmode", "0"]
            if index == 0
            else ["-join", f"127.0.0.1:{port}", "-port", str(port + 1)]
        )
        cmd = [
            str(native.ENGINE),
            "-iwad",
            str(game),
            "-file",
            str(out / "checks.pk3"),
            "-noautoload",
            "-nomouse",
            "-window",
            "-width",
            "640",
            "-height",
            "480",
            "-config",
            str(folder / "native.ini"),
            "-savedir",
            str(folder),
            *network,
            "+logfile",
            str(log),
            "+map",
            "MAP03" if save else "MAP02",
            "+exec",
            str(folder / "run.cfg"),
        ]
        rc = native.run_private(cmd, folder, log, time.monotonic() + 110)
        text = log.read_text(errors="replace")
        evidence = [
            line
            for line in text.splitlines()
            if line.startswith(("AUDIT ", "CA434 RESULT"))
        ]
        print(index, rc, evidence, flush=True)
        expected = "CA434 RESULT prepared" if save else "AUDIT coop=1 "
        if (
            rc
            or len(evidence) != 1
            or not evidence[0].startswith(expected)
            or any(
                t in text.lower()
                for t in ("ca434 fail", "out of sync", "desync", "vm execution aborted")
            )
            or (save and not list(folder.glob("save*.zds")))
        ):
            raise RuntimeError(text[-1200:])
        return evidence[0]

    with ThreadPoolExecutor(max_workers=2) as pool:
        host = pool.submit(peer, 0)
        time.sleep(0.5)
        guest = pool.submit(peer, 1)
        results = [host.result(), guest.result()]
        if not save and results[0] != results[1]:
            raise ValueError("The two travel clocks disagree")
    if not save:
        check_arrival(out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--port", type=int, default=31135)
    parser.add_argument(
        "--save",
        action="store_true",
        help="Prepare a #434 save instead of testing travel",
    )
    args = parser.parse_args()
    run(args.game.resolve(), args.output.resolve(), args.port, args.save)
