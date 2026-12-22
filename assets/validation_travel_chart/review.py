"""Run the chart on a separate GZDoom profile. Fixtures never ship in the game."""
import argparse
from pathlib import Path
import subprocess
from zipfile import ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
SCENES = {
    "trip": ("CAAT05", "netevent qa_seed 0 1", 6),
    "closed": ("CAAT05", "netevent qa_seed 0 2", 3),
    "first": ("CAAT05", "", 6),
    "south": ("CAAT60", "netevent qa_seed 1 0", 61),
    "ice": ("CAAT64", "netevent qa_seed 1 0", 65),
    "mines": ("CAAT37", "netevent qa_seed 1 0", 38),
    "hell": ("CAAT50", "netevent qa_seed 1 0", 51),
    "pass": ("CAAT78", "netevent qa_seed 0 0", 79),
    "moon": ("CAAT78", "netevent qa_seed 1 0", 79),
    "sea": ("CAAT59", "netevent qa_seed 1 0", 60),
}


def prepare(out, scene):
    out.mkdir(exist_ok=True, parents=True)
    with ZipFile(out / "review.pk3", "w") as fixture:
        fixture.writestr(ZipInfo("ZSCRIPT"), (HERE / "probe.zs").read_bytes())
        fixture.writestr(ZipInfo("MAPINFO"), b'GameInfo { AddEventHandlers="ChartQA" }\n')
    start, setup, target = SCENES[scene]
    (out / "review.ini").write_text(
        "[GlobalSettings]\nvid_fullscreen=false\ni_pauseinbackground=false\nvid_activeinbackground=true\n"
        "vid_lowerinbackground=false\nsnd_mastervolume=0.05\nvid_vsync=false\nvid_maxfps=60\n"
        "language=es\nr_models=true\nvid_preferbackend=1\n", encoding="ascii")
    (out / "chart.cfg").write_text(
        f'bind g "ca_chart";vid_maxfps 60;wait 85;{setup};wait 5;ca_chart;wait 9;event qa_pick {target}\n',
        encoding="ascii")
    return start


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--engine", type=Path, required=True)
    cli.add_argument("--game", type=Path, required=True)
    cli.add_argument("--output", type=Path, required=True)
    cli.add_argument("scene", choices=SCENES)
    args = cli.parse_args()
    start = prepare(args.output, args.scene)
    subprocess.run([str(args.engine.resolve(strict=True)), "-noautoload", "-iwad",
                    str(args.game.resolve(strict=True)), "-file", "review.pk3", "-config",
                    "review.ini", "-savedir", ".", "-shotdir", ".", "-window", "-width",
                    "1440", "-height", "810", "+logfile", "engine.log", "+map", start, "+exec",
                    "chart.cfg"], cwd=args.output, check=True)


if __name__ == "__main__":
    main()
