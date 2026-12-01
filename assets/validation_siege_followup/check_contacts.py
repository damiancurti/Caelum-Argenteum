"""Run the native structure-contact regression, save the scene, and reload it muted."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / "validation_siege_queries"))
from regress import compare, native, overlay


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--candidate-overlay", type=Path, help="Optional isolated production candidate")
    args = parser.parse_args()
    if compare.active_engines():
        raise RuntimeError("Another live engine owns the test desktop")
    game = args.game.resolve()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    lab = ROOT / "build/issue413/checks.pk3"
    if not lab.exists():
        subprocess.run([sys.executable, str(ROOT / "assets/validation_581/prepare.py")], check=True)
    proof = out / "contacts.pk3"
    overlay(proof, "SiegeContactRegression", (HERE / "contact_regression.zs").read_text(encoding="utf-8"))
    addons = ([args.candidate_overlay.resolve()] if args.candidate_overlay else []) + [lab, proof]
    for phase in ("fresh", "reload"):
        folder = out / phase
        if phase == "fresh":
            entry = ["+map", "CAA413"]
            commands = "netevent ca_followup_contact_start; wait 5; save followup"
            expected = r"^CONTACT_FOLLOWUP RESULT fresh passed=\d+ failed=0$"
        else:
            folder.mkdir()
            shutil.copyfile(out / "fresh/followup.zds", folder / "followup.zds")
            entry = ["-loadgame", "followup.zds"]
            commands = "netevent ca_followup_contact_load"
            expected = r"^CONTACT_FOLLOWUP RESULT load passed=\d+ failed=0$"
        for line in native(game, folder, addons, entry, commands, expected):
            print(line)


if __name__ == "__main__":
    main()
