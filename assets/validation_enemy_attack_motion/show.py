"""Open the silent, interactive enemy attack review on an independent game package."""
import argparse
import json
import re
from pathlib import Path
import subprocess
import tempfile

from check import ROOT, fixture
from run_layouts import ENGINE, run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game", type=Path, required=True)
    parser.add_argument("--actor", type=int, default=18, choices=range(1, 92), metavar="1..91")
    parser.add_argument("--development", action="store_true", help="Layer current attack sources over an earlier game.")
    parser.add_argument("--verify", action="store_true", help="Cycle through the stage with a private engine and quit automatically.")
    args = parser.parse_args()
    game = args.game.resolve(strict=True)
    output = ROOT / "build/enemy-attacks-961/manual"
    output.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix="session-", dir=output))
    probe = fixture(stage, args.development, manual=True)
    if args.verify:
        switches = "; ".join(f"netevent attack961_show {i}; wait 12" for i in range(1, 92))
        commands = ("con_notifytime 0; wait 20; netevent attack961_trace; " + switches +
                    "; netevent attack961_show 78; wait 10; netevent attack961_switch; wait 95; "
                    "netevent attack961_switch; wait 95; netevent attack961_repeat; wait 16; "
                    "netevent attack961_step -1; wait 32; screenshot automaton.png; "
                    "netevent attack961_show 18; wait 22; screenshot mandinga.png; wait 16; quit")
        log = run(game, stage / "smoke", ["-rngseed", "961", "+map", "MOTION"], commands, [probe], timeout=150)
        ids = {int(i) for i in re.findall(r"ATTACK_SHOW (\d+) ", log)}
        clone = re.findall(r"ATTACK_SHOW_CLONE 78 (\d+) (\d+)", log)
        if ids != set(range(1, 92)) or {k for k,v in clone if v == "1"} != {"1","2"}:
            raise ValueError(f"Incomplete inspection: {len(ids)} actors, clone attacks {clone}")
        poses = {m: sorted({int(i) for i in re.findall(rf"ATTACK_SHOW_FRAME 78 {m} \d+ (\d+)",log)}) for m in (1,2)}
        if any(len(values)<2 for values in poses.values()):
            raise ValueError(f"Static clone pose: {poses}")
        print(json.dumps({"entries":len(ids),"clone_cast_and_sword":poses,"evidence":str(stage)}))
        return 0
    config = stage / "review.ini"
    config.write_text("[GlobalSettings]\nvid_fullscreen=false\ni_pauseinbackground=false\n"
                      "vid_activeinbackground=true\nsnd_mastervolume=0\n", encoding="utf8")
    cfg = stage / "show.cfg"
    cfg.write_text('snd_mastervolume 0\ncon_notifytime 0\n'
                   'bind leftarrow "netevent attack961_step -1"\nbind rightarrow "netevent attack961_step 1"\n'
                   'bind uparrow "netevent attack961_switch"\nbind downarrow "netevent attack961_switch"\n'
                   'bind space "netevent attack961_repeat"\n'
                   f'wait 20; netevent attack961_show {args.actor}\n', encoding="utf8")
    print("Flechas izquierda/derecha: personaje | Arriba/abajo: ataque | Espacio: repetir", flush=True)
    command = [str(ENGINE), "-noautoload", "-nosound", "-iwad", str(game), "-file", str(probe),
               "-savedir", str(stage), "-config", str(config), "-window", "-width", "1280", "-height", "720",
               "+map", "MOTION", "+logfile", str(stage/"engine.log"), "+exec", str(cfg)]
    return subprocess.call(command, cwd=stage)


if __name__ == "__main__":
    raise SystemExit(main())
