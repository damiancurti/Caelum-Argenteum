"""Open the Spanish card table in the independent game with isolated saves."""
import ctypes
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
WORK = ROOT / "build/cards"
RELEASE = WORK / "mesas-5.18.54"


def main():
    exe = os.environ.get("GZDOOM_EXE") or shutil.which("gzdoom") or str(
        Path(os.environ.get("ProgramFiles(x86)", "C:/Program Files (x86)")) / "GZDoom/gzdoom.exe"
    )
    if not Path(exe).is_file():
        raise SystemExit("Set GZDOOM_EXE to the installed GZDoom 4.14.2 executable.")
    directory = WORK / "mesa-personal"
    directory.mkdir(parents=True, exist_ok=True)
    package = RELEASE / "caelum_argenteum.ipk3"
    if not package.is_file():
        subprocess.run([sys.executable, "build_release.py", "--output", str(RELEASE)], cwd=ROOT, check=True)
    probe = directory / "mesa-argento.pk3"
    with zipfile.ZipFile(probe, "w") as z:
        z.writestr("ZSCRIPT", 'version "4.14"\n' + (HERE / "table_probe.zs").read_text(encoding="utf-8"))
        z.writestr("MAPINFO", 'GameInfo { AddEventHandlers = "CaelumCardsReview" }\n')
    commands = directory / "mesa.cfg"
    commands.write_text('bind F6 "netevent cards_review"\nwait 100; netevent cards_review\n', encoding="ascii")
    print("Escoba de 15  /  ChinchÃ³n  /  Casita robada", flush=True)
    print("ElegÃ­ con las flechas y Enter, o con el mouse. F6 vuelve a la mesa desde el mapa.", flush=True)
    print("Sonido al 0 %. Los guardados de esta terminal quedan en", directory, flush=True)
    args = [exe, "-iwad", str(package), "-file", str(probe), "-nosound", "-noautoload",
            "-config", str(directory / "mesa.ini"), "-savedir", str(directory),
            "+logfile", str(directory / "mesa.log"), "+language", "es", "+vid_fullscreen", "0",
            "+i_pauseinbackground", "0", "+map", "MAP01", "+exec", str(commands)]
    keep_awake = ctypes.windll.kernel32.SetThreadExecutionState
    while True:
        keep_awake(0x80000001)
        try:
            result = subprocess.run(args, cwd=directory)
        finally:
            keep_awake(0x80000000)
        if result.returncode:
            raise SystemExit(result.returncode)
        print("Enter para volver a abrir la mesa. Escribí salir para cerrar la terminal.", flush=True)
        if input().strip().lower() == "salir":
            break


if __name__ == "__main__":
    main()
