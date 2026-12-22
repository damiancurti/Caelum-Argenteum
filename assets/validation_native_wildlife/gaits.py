"""Build a local, unshipped three-animal gallery and verify the terrestrial gaits."""
from pathlib import Path
import re
import sys
import zipfile

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SRC = ROOT / "src"
DATA = SRC / "caelum/data"
sys.path.insert(0, str(ROOT / "assets/generators"))
from character_mesh_frames import read_model


def prepare(out):
    with zipfile.ZipFile(out / "muestra.pk3", "w") as fixture:
        fixture.writestr(zipfile.ZipInfo("ZSCRIPT"), b'version "4.14.2"\n' + (HERE / "gaits.zs").read_bytes())
        fixture.writestr(zipfile.ZipInfo("MAPINFO"), 'GameInfo { AddEventHandlers="FaunaQA" }\n')
    binds = {"c": "qa_gait 0", "t": "qa_gait 1", "r": "qa_gait 2", "l": "qa_roam",
             "v": "qa_turn", "f": "qa_freeze", "h": "qa_help", "rightarrow": "qa_next",
             "leftarrow": "qa_prev"}
    commands = [f'bind {key} "netevent {event}"' for key, event in binds.items()]
    commands.extend(["show_messages false", "con_notifytime 0", "screenblocks 12", "crosshair 0",
                     "r_drawplayersprites false",
                     "netevent qa_show_fauna", "wait 4", "+lookdown", "wait 4", "-lookdown"])
    return "; ".join(commands)


def check():
    review = (HERE / "gaits.zs").read_text("utf8")
    cases = set(re.findall(r"'(Caelum(?:Wild|Domestic)\w+)'", review))
    models = set()
    for suffix, binding in (("", "atlas_wildlife"), ("Native", "native_wildlife"), ("Domestic", "domestic_fauna")):
        source = DATA / ("Caelum" + suffix + ("Species" if suffix == "Domestic" else "WildlifeSpecies") + ".zs")
        definitions = (DATA / (binding + ".modeldef")).read_text("utf8")
        for actor, parent, block in re.findall(r"class (\w+) : (\w+)\n(.*?)\n}", source.read_text("utf8"), re.S):
            model = re.search(r"Model " + actor + r"\s*\{([^}]+)}", definitions)[1]
            path = SRC / "models/caelum/fauna" / re.search(r'Model 0 "([^"]+)"', model)[1]
            bank = re.search(r"Spawn: (\w+) ABCD 8", block)[1]
            assert f"Walk: {bank} EFGHIJKL 3" in block
            ground = parent in ("CaelumAtlasWildlife", "CaelumDomesticAnimal")
            frames = "ABCDEFGHIJKL" + ("MNOPQRSTUVWX" if ground else "")
            assert re.findall(r"FrameIndex (\w+) (.) 0 (\d+)", model) == [
                (bank, letter, str(i)) for i, letter in enumerate(frames)]
            if suffix != "Domestic":
                for letter in frames:
                    assert (SRC / f"sprites/caelum/fauna/{bank}{letter}0.png").is_file()
            surfaces = read_model(path.read_bytes())
            assert all(len(s.positions) == len(frames) for s in surfaces)
            if not ground:
                assert "Run:" not in block and actor not in cases
                continue
            cases.remove(actor)
            run = block.split("Run:")[1]
            states = re.findall(bank + r" ([A-X]+) 1(.*)", run)
            assert "".join(letters for letters, _ in states) == frames[12:]
            assert [letters for letters, action in states if "Roam()" in action] == list("MPSV")
            assert run.splitlines()[-2].strip() == "Loop;"
            if path in models:
                continue
            models.add(path)
            poses = np.concatenate([s.positions for s in surfaces], axis=1)
            assert len({p.tobytes() for p in poses}) == len(frames), actor
            z = poses[12:, :, 2].min(axis=1)
            assert z.min() > 0 and z.max() > z.min(), actor
            feet = poses[0, :, 2] < poses[0, :, 2].max() * .15
            assert np.ptp(poses[12:, feet, 0], axis=0).max() > np.ptp(poses[4:12, feet, 0], axis=0).max(), actor
    assert not cases and len(models) == 19
    print("19 running skeletons, all gallery classes, stride cadence, contact and flight verified.")


if __name__ == "__main__":
    check()
