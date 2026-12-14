"""Create a native siege checkpoint with limited Barracas admissions and ordinary AI."""

from pathlib import Path
import argparse
import sys
import time
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "assets/validation_troop_performance"))
import compare as native

CONFIG = native.CONFIG.replace("snd_mastervolume=0", "snd_mastervolume=0.05")


def prepare(game, output, total):
    if total != 1590 and not 3 <= total <= 500:
        raise ValueError("Use a small siege census or the unmodified Barracas deployment")
    if native.active_engines():
        raise RuntimeError("Wait for exclusive GZDoom use")
    folder = output / str(total)
    folder.mkdir(parents=True, exist_ok=False)
    bootstrap = folder / "bootstrap.pk3"
    overlay = folder / "diagnostic.pk3"
    with native.FixtureArchive(bootstrap, "w") as z:
        z.writestr(
            "ZSCRIPT",
            b'version "4.14.2"\n' + (native.REFERENCE / "bootstrap.zs").read_bytes(),
        )
        z.writestr("MAPINFO", 'gameinfo { AddEventHandlers="CaelumSiege953Bootstrap" }')
    with zipfile.ZipFile(game) as base, native.FixtureArchive(overlay, "w") as z:
        names = {n.lower(): n for n in base.namelist()}

        def read(name):
            return base.read(names[name.lower()]).decode("utf8").replace("\r\n", "\n")

        if total == 1590:
            attackers = 988
            z.writestr("diagnostic.txt", "Unmodified production deployment")
        else:
            attackers = round((total - 1) * 0.625)
            native.write_admissions(read, z, attackers, total - 1 - attackers)
    config = folder / "native.ini"
    config.write_text(CONFIG, encoding="ascii")
    cfg = folder / "save.cfg"
    cfg.write_text("wait 3750; save mature; wait 35; quit\n", encoding="ascii")
    log = folder / "engine.log"
    cmd = [
        str(native.ENGINE),
        "-iwad",
        str(game),
        "-file",
        str(bootstrap),
        str(overlay),
        "-noautoload",
        "-nomouse",
        "-rngseed",
        "428",
        "-window",
        "-width",
        "1280",
        "-height",
        "720",
        "-config",
        str(config),
        "-savedir",
        str(folder),
        "+logfile",
        str(log),
        "+map",
        "MAP03",
        "+exec",
        str(cfg),
    ]
    print("Preparing", total, attackers, total - 1 - attackers, flush=True)
    native.keep_display_on()
    try:
        rc = native.run_private(cmd, folder, log, time.monotonic() + 320)
    finally:
        native.release_display()
    lines = [
        x
        for x in log.read_text("utf8", errors="replace").splitlines()
        if "PERF940 SNAP" in x
    ]
    if rc or len(lines) != 1 or not (folder / "mature.zds").is_file():
        raise RuntimeError((folder, rc, lines))
    print(lines[0], flush=True)
    if int(lines[0].split()[5]) != total:
        raise RuntimeError("Unexpected checkpoint census")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("game", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("sizes", type=int, nargs="+")
    args = p.parse_args()
    for n in args.sizes:
        prepare(args.game.resolve(), args.output.resolve(), n)
