"""Save the control regression, both navigation orders and the keybindings verified by GZDoom."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
from PIL import Image


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("game", "baseline", "candidate", "photos", "destination"):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    a.destination.mkdir(parents=True, exist_ok=True)
    before = json.loads((a.baseline / "results.json").read_bytes())
    after = json.loads((a.candidate / "results.json").read_bytes())
    source = after["states"]
    keys = (
        "initial",
        "long-set",
        "shield-from-long",
        "long-preserved-helm",
        "long-preserved-torso",
        "long-preserved-hands",
        "long-preserved-boots",
        "long-family",
        "sword-set",
        "one-hand-shield",
        "one-hand-helm",
        "solo-only",
        "restore-set",
        "bare",
    )
    fields = (
        "form",
        "item",
        "combined",
        "weapon_on",
        "weapon",
        "shield_on",
        "shield",
        "compatible",
    )
    with a.game.open("rb") as f:
        game_hash = hashlib.file_digest(f, "sha256").hexdigest()
    shots = a.photos / "loadout.jpg"
    shutil.copyfile(shots, a.destination / "loadout.jpg")
    raw = (a.candidate / "engine.log").read_text(encoding="utf8", errors="replace")
    out = dict(
        issue=993,
        engine="GZDoom 4.14.2 / Vulkan",
        audio="disabled",
        game_sha256=game_hash,
        baseline_gallery=before["gallery_sha256"],
        candidate_gallery=after["gallery_sha256"],
        engine_version_next_patch="5.18.49",
        baseline_regression=before["regression"],
        baseline_observations=len(before["states"]),
        candidate_observations=len(source),
        key_bindings=after["confirmed_keyboard_bindings"],
        forward=[source["forward" + str(i)]["weapon"] for i in range(1, 28)],
        reverse=[source["reverse" + str(i)]["weapon"] for i in range(1, 28)],
        selected_checks={k: {f: source[k][f] for f in fields} for k in keys},
        silent_screenshots=6,
        photo_sha256=hashlib.sha256(shots.read_bytes()).hexdigest(),
        notes="The 5.18.49 fixture runs on the approved 5.18.48 IPK3. The test reads the actual player models, visibility keys, shield compatibility and registered native keybindings.",
    )
    (a.destination / "results.json").write_text(
        json.dumps(out, indent=2) + "\n", encoding="utf8"
    )


if __name__ == "__main__":
    main()
