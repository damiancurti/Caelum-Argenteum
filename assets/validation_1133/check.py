"""Run the #1133 visual and numerical probes in a private GZDoom desktop."""
import argparse
import re
import shutil
import sys
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from assets.validation_urban_door_visibility.check_street_views import run_private


def verify(log):
    checks = [dict(re.findall(r"(\w+)=([0-9.]+)", line)) for line in log.splitlines()
              if line.startswith("CHECK ")]
    shots = re.findall(r"^ATTACK aim=([\d.]+) physical=([\d.]+) expected=([\d.]+) magic=([\d.]+) expected=([\d.]+)", log, re.M)
    assert len(checks) == len(shots) == 20, (len(checks), len(shots))
    for sample, (aim, physical, expected, magic, expected_magic) in zip(checks, shots):
        assert sample["npc"] == sample["user"] == aim, sample
        assert physical == expected and magic == expected_magic, sample
    assert [float(c["light"]) for c in checks[:4]] == [208, 176, 144, 112]
    assert "light=112..208 target=112" in log
    assert "WALL ambient=112 blocked=112.00 open=255.00" in log
    assert "WALL end=0" in log
    assert [int(c["n"]) for c in checks[4:9]] == [1, 0, 1, 0, 1]
    assert float(checks[8]["me"]) == 255 and float(checks[8]["light"]) == 112
    assert float(checks[9]["fresh"]) == 0.5 and float(checks[10]["user"]) == 0.75
    assert int(checks[11]["glare"]) > 0 and int(checks[12]["glare"]) == 0
    assert int(checks[12]["adapt"]) == 0 and int(checks[14]["adapt"]) == 1050
    assert abs(float(checks[14]["user"]) - 0.89583333) < 0.00001
    for index in (4, 6, 15, 17, 19):
        assert float(checks[index]["light"]) > 112
    for index in (5, 7, 16, 18):
        assert float(checks[index]["light"]) == 112 and int(checks[index]["n"]) == 0
    print("20 light and aim samples passed")


def commands():
    cfg = ["wait 75", "event gal_close", "netevent gal_setup 0", "wait 10", "event gal_close",
           "r_drawplayersprites 0", "crosshair 0", "fov 90", "show_messages 0",
           "netevent lab_subject", "wait 10"]

    def snap(key, name, delay=10):
        if key:
            cfg.append("netevent lab_" + key)
        cfg.extend([f"wait {delay}", "netevent lab_log", "wait 1", "screenshot " + name + ".png", "wait 3"])

    snap('clock 720 0', 'dia')
    snap('clock 1180 0', 'ocaso')
    snap('clock 0 0', 'noche')
    cfg += ['save midnight', 'wait 8']
    snap('clock 1290 1', 'tormenta')
    snap('fogata 1', 'fogata')
    cfg += ['save lamp', 'wait 5']
    snap('fogata 0', 'apagada')
    snap('torch', 'antorcha')
    snap('torch', 'sinantorcha')
    snap('spell', 'hechizo')
    cfg += ['netevent lab_reset', 'wait 3', 'netevent lab_wall', 'wait 2']
    snap('sector 0', 'total', 1)
    snap('adapt', 'adaptada0')
    snap('sector 192', 'destello', 2)
    snap('', 'recuperada', 175)
    snap('sector 112', 'penumbra')
    snap('', 'adaptada', 1052)
    snap('magic', 'proyectil', 3)
    snap('endmagic', 'sinmagia')
    snap('beast', 'almamula')
    snap('beast', 'sinbestia')
    snap('wisp', 'luzmala')
    cfg += ['wait 4', 'quit']
    return cfg


def run(engine, game, out, scenario, save=None, lights=True):
    out.mkdir(parents=True, exist_ok=False)
    config = out / "session.ini"
    config.write_text("""[GlobalSettings]
vid_fullscreen=false
vid_preferbackend=1
vid_activeinbackground=true
i_pauseinbackground=false
vid_lowerinbackground=false
snd_mastervolume=0.05
snd_musicvolume=0
vid_maxfps=60
language=es
show_messages=false
""")
    with zipfile.ZipFile(out / "light.pk3", "x") as fixture:
        fixture.writestr("MAPINFO", 'gameinfo { AddEventHandlers="CaLightLab" }\n')
        fixture.writestr("ZSCRIPT", 'version "4.14.2"\n' + (HERE / "light_lab.zs").read_text(encoding="utf8"))
    start = ["+map", scenario]
    if save:
        shutil.copyfile(save, out / "reload.zds")
        start = ["-loadgame", "reload.zds"]
        cfg = ["wait 35", "event gal_close", "netevent lab_log", "wait 10",
               "netevent lab_clock 720 0", "wait 15", "netevent lab_log", "wait 8", "quit"]
    elif scenario == "CABARRAS":
        cfg = commands()
    else:
        cfg = ["wait 100", "event gal_close", "netevent lab_hour 12", "wait 14", "netevent lab_log",
               "netevent lab_hour 0", "wait 14", "netevent lab_log", "wait 4", "quit"]
    if not lights:
        cfg.insert(0, "gl_lights 0")
    (out / "start.cfg").write_text("; ".join(cfg) + "\n")
    log = out / "engine.log"
    command = [str(engine), "-nosound", "-noautoload", "-iwad", str(game), "-file", str(out / "light.pk3"),
               "-config", str(config), "-savedir", str(out), "-window", "-width", "1280", "-height", "720",
               "+logfile", str(log), "-rngseed", "428", *start, "+exec", str(out / "start.cfg")]
    code = run_private(command, out, log, time.monotonic() + 180)
    result = log.read_text(encoding="utf8", errors="replace")
    assert code == 0 and "VM execution aborted" not in result, result[-1024:]
    if save:
        assert "light=208..208 target=208" in result, result[-850:]
        if save.stem == "midnight":
            assert "light=144..208 target=144" in result
        if save.stem == "lamp":
            assert "light=112..208 target=112" in result and "CHECK n=1 " in result
    elif scenario == "CABARRAS":
        verify(result)
    else:
        levels = re.findall(r" light=(\d+\.\.\d+) target=(\d+)", result)
        assert len(levels) == 2 and levels[0] == levels[1], levels
    print(out, "passed", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("engine", type=Path)
    parser.add_argument("game", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--map", default="CABARRAS")
    parser.add_argument("--load", type=Path)
    parser.add_argument("--no-lights", action="store_true")
    args = parser.parse_args()
    run(args.engine.resolve(strict=True), args.game.resolve(strict=True), args.out.resolve(),
        args.map, args.load, not args.no_lights)
