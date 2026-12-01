"""Open the measured Barracas checkpoint or select another deployment in the atlas."""
import argparse
import filecmp
import os
from pathlib import Path
import shutil
import subprocess
import sys
from zipfile import ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ENGINE = Path(os.environ.get("ProgramFiles(x86)", "C:/Program Files (x86)")) / "GZDoom/gzdoom.exe"
CONFIG = """[GlobalSettings]
language=es
snd_mastervolume=0
vid_fullscreen=false
vid_activeinbackground=true
vid_lowerinbackground=false
i_pauseinbackground=false
vid_preferbackend=1
vid_vsync=false
vid_maxfps=0
cl_capfps=false
vid_fps=true
"""


def prepare(review, checkpoint):
    review.mkdir(parents=True, exist_ok=True)
    config = review / "asedio.ini"
    if not config.exists():
        config.write_text(CONFIG, encoding="utf8")
    save = review / "asedio.zds"
    index = 1
    while save.exists() and not filecmp.cmp(checkpoint, save, shallow=False):
        index += 1
        save = review / f"asedio-{index}.zds"
    if not save.exists():
        shutil.copyfile(checkpoint, save)

    bootstrap = review / "arranque.pk3"
    if not bootstrap.exists():
        source = ROOT / "assets/validation_v5_18_30/bootstrap.zs"
        with ZipFile(bootstrap, "x") as archive:
            archive.writestr(ZipInfo("ZSCRIPT"), 'version "4.14.2"\n' + source.read_text(encoding="utf8"))
            archive.writestr(ZipInfo("MAPINFO"), 'gameinfo {AddEventHandlers="CaelumSiege953Bootstrap"}')
    return config, save, bootstrap


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path, help="Standalone game next to its art companion")
    parser.add_argument("checkpoint", type=Path, help="Mature #953 siege save")
    parser.add_argument("review", type=Path, help="Private directory for the manual test")
    args = parser.parse_args()
    game, checkpoint, review = (p.resolve() for p in (args.game, args.checkpoint, args.review))
    for path in (game, game.with_name("caelum_art.pk3"), checkpoint, ENGINE):
        if not path.is_file():
            parser.error(f"Missing {path}")
    config, save, bootstrap = prepare(review, checkpoint)
    print("\nCaelum Argenteum · Asedio de Barracas al Sud\n")
    while True:
        print("1   Entrar al asedio medido, con todos los sistemas, jugador protegido y contador de FPS")
        print("2   Abrir el atlas para elegir una población con «asedio N»")
        print("3   Ver la tabla de rendimiento por sistema")
        print("0   Salir\n")
        choice = input("Elegí una opción > ").strip()
        if choice in ("0", "salir"):
            return
        if choice == "1":
            log = review / "prueba.log"
            command = [str(ENGINE), "-iwad", str(game), "-file", str(bootstrap), "-noautoload", "-nosound",
                       "-rngseed", "428", "-window", "-width", "1280", "-height", "720", "-config", str(config),
                       "-savedir", str(review), "+logfile", str(log), "-loadgame", save.name]
            result = subprocess.run(command, cwd=review)
            if result.returncode:
                print(f"GZDoom terminó con el código {result.returncode}. Registro en {log}")
        elif choice == "2":
            atlas = ROOT / "assets/validation_v5_18_22/review_atlas.py"
            subprocess.run([sys.executable, "-X", "utf8", str(atlas), "--game", str(game)], cwd=ROOT)
        elif choice == "3":
            os.startfile(HERE / "ablation.csv")


if __name__ == "__main__":
    main()
