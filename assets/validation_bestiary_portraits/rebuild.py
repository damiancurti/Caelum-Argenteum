"""Materialize the authored face cells and sockets on the existing rigs and re-export their native poses."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import importlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [
    str(ROOT),
    str(ROOT / "assets/generators"),
    str(ROOT / "build/atlas-lib"),
]
from generate_bestiary_portraits import SOURCE, render


def save(path, data):
    blob = (json.dumps(data, indent=2) + "\n").encode()
    if not path.is_file() or path.read_bytes() != blob:
        path.write_bytes(blob)


def sources():
    outputs, records = render()
    for path, blob in outputs.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.is_file() or path.read_bytes() != blob:
            path.write_bytes(blob)
    rows = json.loads((SOURCE / "DESIGN.json").read_bytes())["species"]
    for name, r in rows.items():
        path = ROOT / r["design"]
        design = json.loads((ROOT / r.get("original_design", r["design"])).read_bytes())
        face = next(
            v
            for v in design["shapes"]
            if v.get("front_projection")
            and (
                v["kind"] == "face"
                or "continuous" in v.get("name", "")
                and "cranium" in v["name"]
            )
        )
        projection = face["front_projection"]
        ys = projection["y_bounds"]
        zs = projection["z_bounds"]
        width = ys[1] - ys[0]
        height = zs[1] - zs[0]
        bumps = face["front_deformation"]
        bumps[:] = [b for b in bumps if b.get("source_issue") != 980]
        for u, v in r["eyes_uv"]:
            y = ys[0] + u * width
            z = zs[1] - v * height
            for lift, rise, w, h in (
                (-0.30, 0, 0.105, 0.074),
                (0.080, 0.084, 0.125, 0.041),
                (0.040, -0.075, 0.100, 0.037),
            ):
                bumps.append(
                    {
                        "depth": round(lift * face["radii"][0], 7),
                        "y": round(y, 7),
                        "z": round(z + rise * height, 7),
                        "width_y": round(width * w, 7),
                        "width_z": round(height * h, 7),
                        "source_issue": 980,
                    }
                )
        cf = path.parent / "ANIMATION.json"
        if name == "pombero":
            cf = ROOT / "assets/source/art/pombero_461/ANIMATION.json"
            design["materials"]["portrait"] = {
                "path": "models/caelum/folklore/pombero/portrait.png",
                "native_batch": "portrait",
                "source_file": "../bestiary_portraits_980/materials/pombero461/face.png",
            }
            projection["material"] = "portrait"
        save(path, design)
        conf = json.loads(cf.read_bytes())
        if name != "pombero":
            material = design["materials"][projection["material"]]
            conf["species"][name]["textures"][material["native_batch"]] = records[name][
                "output"
            ]
        if r["design"] in conf["source_sha256"]:
            conf["source_sha256"][r["design"]] = hashlib.sha256(
                path.read_bytes()
            ).hexdigest()
        conf["source_sha256"][records[name]["output"]] = records[name]["sha256"]
        save(cf, conf)

    # The headless Futre shares an atlas file with La Viuda and La Llorona.
    # Every producer of the same named atlas must supply identical pixels.
    replacements = {item["source"]: item["output"] for item in records.values()}
    for folder in {Path(row["design"]).parent for row in rows.values()}:
        config = ROOT / folder / "ANIMATION.json"
        if not config.exists():
            continue
        data = json.loads(config.read_bytes())
        for item in data.get("species", {}).values():
            for batch, path in item.get("textures", {}).items():
                if path in replacements:
                    item["textures"][batch] = replacements[path]
        save(config, data)

    changed = {r["design"] for r in rows.values()}
    for cf in (ROOT / "assets/source/art").glob("*/ANIMATION.json"):
        conf = json.loads(cf.read_bytes())
        refs = conf.get("source_sha256", {})
        if not isinstance(refs, dict) or not changed.intersection(refs):
            continue
        for rel in changed.intersection(refs):
            refs[rel] = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
        save(cf, conf)


MODULES = (
    "head_apparition_models",
    "period_apparition_models",
    "forest_guardian_models",
    "austral_figure_models",
    "witch_figure_models",
    "land_figure_models",
    "bestiary_figure_models",
    "distinct_form_models",
    "guardian_models",
    "duende_models",
    "pombero_combat_model",
)


def sync_portables():
    """The portable OBJ material libraries keep a local copy of their production atlas."""
    for name in MODULES:
        module = importlib.import_module("generate_" + name)
        folder = module.SOURCE / "editable/src" / module.MODEL_PATH
        if not folder.is_dir():
            continue
        for portable in folder.glob("*.png"):
            body = (ROOT / "src" / module.MODEL_PATH / portable.name).read_bytes()
            if portable.read_bytes() != body:
                portable.write_bytes(body)


def export(name):
    mod = importlib.import_module("generate_" + name)
    result = mod.output_files()
    changed = 0
    for key, blob in result.items():
        target = (
            mod.SOURCE / "EXPORT.json"
            if key == "manifest.json"
            else mod.SOURCE / key
            if key.startswith("editable/") or "/" not in key
            else ROOT / "src" / key
        )
        if (
            name == "pombero_combat_model"
            and key.startswith("models/")
            and key.endswith("face.png")
        ):
            continue
        if target.is_file() and target.read_bytes() == blob:
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(blob)
        changed += 1
    print(name, changed, flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--family", choices=MODULES)
    ap.add_argument("--sources", action="store_true")
    args = ap.parse_args()
    if args.family:
        export(args.family)
    elif args.sources:
        sources()
        from refresh import refresh

        refresh()
    else:
        sources()
        from refresh import refresh
        from painted_pombero import bind

        refresh()

        def run(name):
            subprocess.run(
                [sys.executable, "-B", str(Path(__file__).resolve()), "--family", name],
                check=True,
                cwd=ROOT,
            )

        with ThreadPoolExecutor(max_workers=3) as pool:
            list(pool.map(run, MODULES))
        bind()
        sync_portables()
        for name in ("generate_enemy_attack_motion.py", "generate_bestiary_falls.py"):
            subprocess.run(
                [sys.executable, "-B", str(ROOT / "assets/generators" / name)],
                cwd=ROOT,
                check=True,
            )
        refresh()
