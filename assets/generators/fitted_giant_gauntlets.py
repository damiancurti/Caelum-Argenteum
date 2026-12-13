"""Register the two inventory shells to independent hand and sleeve tracks."""

import numpy as np

from character_mesh_frames import ROOT, Surface, read_model, subset
from generate_worn_equipment import atlas
from held_weapon_geometry import obj_groups, unit


def attachments(body, record):
    source = ROOT / "src" / record["source"]
    pieces = read_model(source.read_bytes())
    atlas(record["module"], pieces, write_image=False)
    groups = obj_groups(
        ROOT / "assets/source/art/inventory_models_647" / source.parent.name
        / "editable" / (source.stem + ".obj")
    )
    shader = "models/caelum/players/gear/" + record["module"] + ".png"
    result = []
    for side, label in ((1, "left"), (-1, "right")):
        # Undo the tabletop splay using the centers of the two modeled rims.
        cuff = groups[label + "_trim2"].mean(axis=(0, 1))
        wrist = groups[label + "_trim0"].mean(axis=(0, 1))
        axis = unit(wrist - cuff)
        normal = np.array([0., -side, 0.])
        basis = np.column_stack((np.cross(normal, -axis), normal, -axis))
        fingers = groups[label + "_finger1"].reshape(-1, 3)
        length = ((fingers - cuff) @ axis).max()
        palm = body.drivers["palm" + str(side)]
        hand = body.drivers["hand" + str(side)]
        arm = body.drivers["arm" + str(side)]
        center = np.mean(palm.bounds, axis=0)
        # The widest cuff reaches along the sleeve, with room beyond the fingertips.
        scale = (palm.bounds[1][2] - hand.bounds[0][2]) / (length - np.linalg.norm(wrist-cuff))
        for surface in pieces:
            selected = surface.positions[0, surface.faces, 0].mean(axis=1) * side < 0
            piece = subset(surface, selected)
            if piece is None:
                continue
            unique, ids = np.unique(np.column_stack((piece.positions[0], piece.uv)), axis=0, return_inverse=True)
            local = (unique[:, :3] - wrist) @ basis * scale
            neutral = local + center
            # The wrist rim sits above the palm and the open cuff surrounds the forearm.
            neutral[:, 2] += np.ptp(palm.tracks[0, :, 2]) / 4
            low = palm.bounds[1][2]
            high = low + np.ptp(palm.tracks[0, :, 2])
            t = np.clip((neutral[:, 2] - low)/(high-low), 0, 1)
            blend = (t*t*(3-2*t))[:, None]
            levels, centers, _ = arm.drape_tracks
            for coordinate in (0, 1):
                arm_center = np.interp(neutral[:, 2], levels, centers[:, 0, coordinate])
                neutral[:, coordinate] += blend[:, 0]*(arm_center-center[coordinate])
            frames = palm.drape(neutral)*(1-blend) + arm.drape(neutral)*blend
            result.append(Surface(frames, ids.reshape(-1)[piece.faces], unique[:, 3:], shader))
    return result
