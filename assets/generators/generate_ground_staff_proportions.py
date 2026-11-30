"""Fit the five dropped weapon meshes to the art direction shared with their worn modules."""

import argparse
import json
from pathlib import Path
import re

import numpy as np
from scipy.spatial import ConvexHull
from scipy.spatial.distance import pdist, squareform

from character_mesh_frames import encode, read_model
from generate_worn_equipment import ART, LENGTH, SRC, STAFF_PROPORTIONS, WEAPONS

INVENTORY = SRC / "models/caelum/inventory"
DATA = SRC / "caelum/data"
FOLDER = "staff_proportions"
# These bindings provide each existing A frame (and the S479 A–C bank).
# The final catalogue supplies the later SurfaceSkin overrides for Y/Z and B/C.
CATALOGUES = (
    "inventory_bladed_weapons",
    "inventory_magic_weapons",
    "inventory_polearms",
    "inventory_magic_tiers",
    "ground_equipment_tiers",
)


def diameter(points):
    """Return the two furthest vertices regardless of the pickup's diagonal display pose."""
    hull = points[ConvexHull(points).vertices]
    distances = squareform(pdist(hull))
    i, j = np.unravel_index(np.argmax(distances), distances.shape)
    a, b = hull[i], hull[j]
    return a, b, distances[i, j]


def model(source, width, length):
    parts = read_model((INVENTORY / (source + ".md3")).read_bytes())
    coords = np.vstack([s.positions[0] for s in parts])
    a, b, old_length = diameter(coords)
    axis = (b - a) / old_length
    scale = length / old_length if length is not None else 1
    # Anchor the cross-section on the measured long axis. Compressing world X
    # instead would shorten the diagonally presented staff and shear the ferrule.
    for s in parts:
        offset = s.positions[0] - a
        axial = np.outer(offset @ axis, axis)
        s.positions = (a + (axial + (offset - axial) * width) * scale)[None]
    floor = min(s.positions[0, :, 2].min() for s in parts)
    for s in parts:
        s.positions[:, :, 2] -= floor
    return encode(Path(source).stem, parts)


def generated():
    sources = {}
    outputs = {}
    scales = {}
    world = json.loads((ART / "STAFF_PROPORTIONS.json").read_bytes())["world_scale"]
    cm_to_model = (
        world["adult_height_mu"] / world["adult_height_cm"] / world["equipment_actor_scale"]
    )
    dagger = "bladed_weapons/dagger.md3"
    sources[dagger] = dagger
    original = read_model((INVENTORY / dagger).read_bytes())
    dagger_length = diameter(np.vstack([s.positions[0] for s in original]))[2]
    scales[dagger] = LENGTH[WEAPONS.index("dagger")] * cm_to_model / dagger_length
    for label, item in STAFF_PROPORTIONS.items():
        reference = item.get("length_reference")
        length = None
        if reference:
            ref = INVENTORY / "bladed_weapons" / (reference + ".md3")
            points = np.vstack([s.positions[0] for s in read_model(ref.read_bytes())])
            length = diameter(points)[2]
        source = item["ground_source"]
        variants = [source, source + "_t2", source + "_t3"] if label == "scepter" else [source]
        for variant in variants:
            relocated = FOLDER + "/" + Path(variant).name + ".md3"
            sources[variant + ".md3"] = relocated
            blob = model(variant, item["width_factor"], length)
            outputs[INVENTORY / relocated] = blob
            native = diameter(np.vstack([s.positions[0] for s in read_model(blob)]))[2]
            scales[variant + ".md3"] = (
                LENGTH[WEAPONS.index(reference or label)] * cm_to_model / native
            )

    bindings = {}
    for catalogue in CATALOGUES:
        for line in (DATA / (catalogue + ".modeldef")).read_text("utf8").splitlines():
            match = re.fullmatch(
                r'Model (\w+) \{ Path "([^"]+)" Model 0 "([^"]+)"(.*? FrameIndex (\w+) ([A-Z]) 0 0 \})',
                line,
            )
            if not match:
                continue
            cls, folder, filename, tail, sprite, frame = match.groups()
            source = (Path(folder) / filename).relative_to("models/caelum/inventory").as_posix()
            if source not in sources:
                continue
            scale = f"{scales[source]:.8f}"
            tail = tail.replace(" Scale 1 1 1 ", f" Scale {scale} {scale} {scale} ")
            bindings[cls, sprite, frame] = (
                f'Model {cls} {{ Path "models/caelum/inventory" Model 0 "{sources[source]}"{tail}'
            )
    assert len(bindings) == 18, sorted(bindings)
    outputs[DATA / "ground_staff_proportions.modeldef"] = (
        "\n".join(bindings.values()) + "\n"
    ).encode()
    return outputs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for path, data in generated().items():
        if args.check:
            if path.read_bytes() != data:
                raise ValueError(f"Stale staff export: {path}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
