"""Create the immutable full-roster checkpoint through the ordinary MAP03 calendar."""

import argparse
import json
from pathlib import Path
import subprocess
import zipfile
from measure import DEFAULT_GAME, DEFAULT_OUT, ENGINE, FATAL, HERE, digest


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path, nargs="?", default=DEFAULT_OUT / "full")
    p.add_argument("--game", type=Path, default=DEFAULT_GAME)
    args = p.parse_args()
    folder = args.out.resolve()
    folder.mkdir(parents=True, exist_ok=False)
    game = args.game.resolve()
    with zipfile.ZipFile(folder / "bootstrap.pk3", "w") as z:
        z.writestr(
            "ZSCRIPT", 'version "4.14.2"\n' + (HERE / "bootstrap.zs").read_text()
        )
        z.writestr("MAPINFO", 'gameinfo { AddEventHandlers="CaelumSiege953Bootstrap" }')
    ini = folder / "native.ini"
    ini.write_text(
        "[GlobalSettings]\nvid_vsync=false\nvid_maxfps=0\ncl_capfps=false\nvid_preferbackend=1\nvid_fullscreen=false\nvid_activeinbackground=true\nvid_lowerinbackground=false\ni_pauseinbackground=false\nwin_w=1296\nwin_h=759\nsnd_mastervolume=0\nuse_mouse=false\n"
    )
    cfg = folder / "save.cfg"
    cfg.write_text("wait 3750; save mature; wait 35; quit\n")
    log = folder / "engine.log"
    cmd = [
        str(ENGINE),
        "-iwad",
        str(game),
        "-file",
        str(folder / "bootstrap.pk3"),
        "-noautoload",
        "-nosound",
        "-nomouse",
        "-rngseed",
        "428",
        "-window",
        "-width",
        "1280",
        "-height",
        "720",
        "-config",
        str(ini),
        "-savedir",
        str(folder),
        "+map",
        "MAP03",
        "+logfile",
        str(log),
        "+exec",
        str(cfg),
    ]
    with (folder / "process.log").open("wb") as stream:
        subprocess.run(
            cmd, cwd=folder, stdout=stream, stderr=stream, timeout=280, check=True
        )
    text = log.read_text(errors="replace")
    if (
        any(x in text for x in FATAL)
        or "1590 988 601" not in text
        or not (folder / "mature.zds").is_file()
    ):
        raise RuntimeError(
            "Original deployment did not reach the approved comparison roster"
        )
    print(
        json.dumps(
            {
                "game_sha256": digest(game),
                "checkpoint_sha256": digest(folder / "mature.zds"),
            }
        )
    )


if __name__ == "__main__":
    main()
