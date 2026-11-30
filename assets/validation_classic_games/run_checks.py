"""Reproduce the game-rule suite and two-client table checks on Windows."""
import argparse
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile
import time
import zipfile

from review import HERE, RELEASE, ROOT, WORK


def package_probe(path, script, handler, flat=None):
    with zipfile.ZipFile(path, "w") as overlay:
        overlay.writestr("ZSCRIPT", 'version "4.14"\n' + (HERE / script).read_text(encoding="utf-8"))
        overlay.writestr("MAPINFO", f'gameinfo {{ AddEventHandlers = "{handler}" }}')
        if flat:
            with zipfile.ZipFile(flat) as fixture:
                overlay.writestr("maps/MAP03.wad", fixture.read("maps/MAP03.wad"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, default=RELEASE / "caelum_argenteum.ipk3")
    parser.add_argument("--port", default="30392")
    args = parser.parse_args()
    package = args.package.resolve(strict=True)
    exe = os.environ.get("GZDOOM_EXE") or shutil.which("gzdoom") or "C:/Program Files (x86)/GZDoom/gzdoom.exe"
    WORK.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="native-check-", dir=WORK))
    flat = folder / "flat.pk3"
    previous = ROOT / "assets/validation_v5_12_5/run_card_probe.py"
    runpy.run_path(str(previous))["fixture"](flat, 2, owned_surfaces=True)
    package_probe(folder / "rules.pk3", "table_probe.zs", "CaelumCardsReview")
    package_probe(folder / "peer.pk3", "peer_probe.zs", "CaelumCardsPeerCheck", flat)
    processes = []

    def start(label, overlay, commands, entry):
        local = folder / label
        local.mkdir()
        config = local / "test.cfg"
        config.write_text(commands + "\n", encoding="ascii")
        opts = [exe, "-iwad", str(package), "-file", str(folder / overlay), "-noautoload",
                "-nosound", "-noerrordialog", "-config", str(local / "game.ini"),
                "-savedir", str(local), "-stdout", "+vid_fullscreen", "0",
                "+i_pauseinbackground", "0", "+vid_activeinbackground", "1",
                "+cl_capfps", "1", "+exec", str(config), *entry]
        startup = subprocess.STARTUPINFO()
        startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = 0
        with (local / "engine.log").open("wb") as log:
            proc = subprocess.Popen(opts, stdout=log, stderr=subprocess.STDOUT, cwd=local, startupinfo=startup)
        processes.append(proc)

    print(folder, flush=True)
    try:
        start("rules", "rules.pk3", "wait 100; netevent cards_test; wait 360; quit", ["+map", "MAP01"])
        start("host", "peer.pk3", "wait 1100; quit", ["-host", "2", "-port", args.port, "-netmode", "0", "+map", "MAP03"])
        time.sleep(1.5)
        start("guest", "peer.pk3", "wait 1065; quit", ["-join", "127.0.0.1:" + args.port])
        for proc in processes:
            proc.wait(timeout=100)
    finally:
        for proc in processes:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
    for label in ("rules", "host", "guest"):
        log = (folder / label / "engine.log").read_text(encoding="utf-8", errors="replace")
        passed = ("CARDS REGRESSION COMPLETE failures=0" in log if label == "rules" else
                  all(f"CARDS PEER PASS game={game} " in log for game in range(3)))
        if not passed or any(error in log for error in ("CARDS FAIL", "CARDS PEER FAIL", "VM execution aborted", "Script error")):
            raise SystemExit(f"Failed {label}. See {folder / label / 'engine.log'}")
    print("Passed the full game-rule suite and all three two-client tables.")


if __name__ == "__main__":
    main()
