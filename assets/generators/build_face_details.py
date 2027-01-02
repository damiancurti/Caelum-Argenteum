"""Build fitted beard and makeup attachments, portrait layers and software views."""

import os
os.environ["OPENBLAS_NUM_THREADS"] = "1"

import argparse
from concurrent.futures import ProcessPoolExecutor
from io import BytesIO
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

from bake_player_sprites import SRC, HEAD_CELL, head_poses, part, rig, render, mesh, bank
from character_mesh_frames import Surface, encode
from face_detail_sculpt import sculpt
from held_pose_rig import fit, apply
from player_iqm import encode_iqm

ART = json.loads(Path(__file__).with_name("face_details.json").read_bytes())
JOINTS = json.loads((SRC.parent / "assets/source/art/player_motion_1054/EXPORT.json").read_bytes())["joints"]
FOLDER = "models/caelum/portraits/detail"
PAINT = "graphics/caelum/model_sprites/head_details"


def emit(path, data, check):
    target = SRC / path
    if isinstance(data, str):
        data = data.encode("utf8")
    if isinstance(data, Image.Image):
        buffer = BytesIO()
        data.save(buffer, format="PNG", compress_level=5)
        data = buffer.getvalue()
    if check:
        if target.read_bytes() != data:
            raise ValueError(f"Stale face detail {target}")
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)


def texture(female, style):
    # Each swatch has an independent direction of growth or pigment falloff.
    palette = ART["makeup"][style-1] if female else ART["beard"]
    sheet = []
    v, u = np.mgrid[0:128, 0:64] / np.array([127, 63])[:, None, None]
    for tile, color in enumerate(palette):
        rgb = np.array(list(bytes.fromhex(color)))
        if female:
            weight = (0.95 + 0.17*np.sin(v*math.pi)) * (1 - 0.15*np.cos(u*math.tau))
            alpha = [0.91, 0.92, 0.4, 0.85][tile]
            if tile == 2:
                weight *= 1 - 0.11*np.cos(u*math.tau)*np.cos(v*math.tau)
            alpha *= np.clip(np.sin(math.pi*u)*np.sin(math.pi*v)*(1.62 if tile == 2 else 4), 0, 1)**(0.67 if tile == 2 else 0.35)
        else:
            x = u + 0.012*np.sin(7*v+11*u+tile)
            weight = (1.1 + 0.32*np.sin(x*132) + 0.23*np.cos(x*233))*(0.84 + 0.19*v)
            alpha = np.clip((np.sin(math.pi*u)*10 + 0.5*np.sin(x*45))*np.sin(math.pi*v)*2, 0, 1)
        sheet.append(np.dstack((weight[:, :, None]*rgb, alpha*255)))
    return Image.fromarray(np.clip(np.hstack(sheet), 0, 255).astype('u1'))


def attachment(identity, face, check):
    female = identity % 2
    reference = f"head{identity}_{face}"
    heads = [mesh(part(tree, reference, "@occlude", 0)[0])[0] for tree in ("players", "actions")]
    rest = heads[0].positions[0]
    transforms = [fit(rest[::5], head.positions[:, ::5]) for head in heads]
    fits = list(ART["landmarks"][identity])
    if identity < 6:
        cornea = mesh(part("players", reference, "@occlude", 0)[0])[1].positions[0]
        fits[2] = abs(float(cornea[:, 1].mean()))
        fits[3] = float(cornea[:, 2].mean())
    for style in range(1, 5):
        p, tri, uv = sculpt(rest, heads[0].faces, female, style, fits)
        assert len(tri) and np.isfinite(p).all(), (identity, face, style)
        key = f"d{identity}_{face}_{style}"
        skin = f"{FOLDER}/s{female}_{style}.png"
        for tree, (matrix, shift) in zip(("players", "actions"), transforms):
            surface = Surface(apply(matrix, shift, p), tri, uv, skin)
            emit(f"{FOLDER}/{tree}/{key}.md3", encode(key, [surface]), check)
        ids = np.zeros((len(p), 4), "u1")
        ids[:, 0] = JOINTS.index("head")
        weights = np.zeros_like(ids)
        weights[:, 0] = 255
        rest_piece = Surface(p[None], tri, uv, skin)
        emit(f"{FOLDER}/{key}.iqm", encode_iqm([rest_piece], ids, weights, JOINTS), check)


def paint(identity, face, check, poses):
    centers, selected, groups = poses
    reference = f"head{identity}_{face}"
    atlas = Image.new("RGBA", (8*HEAD_CELL, 4*len(selected)*HEAD_CELL))
    for group, sample in enumerate(selected):
        tree, frame = rig(sample)
        mask = part(tree, reference, "@occlude", frame)
        for style in range(1, 5):
            key = f"d{identity}_{face}_{style}"
            skin = f"{FOLDER}/s{identity%2}_{style}.png"
            data = [mask, (f"{FOLDER}/{tree}/{key}.md3", skin, {}, frame, (1., 1., 1.))]
            for turn in range(8):
                angle = -turn*math.pi/4
                if not group:
                    image, (x, y), _ = render(data, angle, density=6, anchor=centers[0], ceiling=1200)
                    tile = Image.new("RGBA", (384, 384))
                    tile.paste(image, (192-x, 192-y))
                    emit(f"graphics/caelum/creator/{identity}/d{face}_{style}_{turn}.png", tile, check)
                image, (x, y), _ = render(data, angle, density=1., anchor=centers[sample])
                dx, dy = HEAD_CELL//2 - x, HEAD_CELL//2 - y
                atlas.paste(image, (turn*HEAD_CELL+dx, (group*4+style-1)*HEAD_CELL+dy))
    emit(f"{PAINT}/d{identity}_{face}.png", atlas, check)


def build(job):
    identity, check, limit = job
    poses = head_poses(identity)
    for face in range(limit):
        attachment(identity, face, check)
        paint(identity, face, check, poses)
    return identity, len(poses[1])


def registry(results, check):
    sprites = []
    actor = ["class CaelumDetailFrames : Actor", "{", "    States", "    {", "    Spawn:"]
    model = ["Model CaelumFaceDetailLayer", "{", '    Path "models/caelum/players"',
             '    Model 0 "conceal.md3"', '    Skin 0 "invisible.png"']
    for identity, groups in results:
        for face in range(8):
            for style in range(4):
                index = (identity*8 + face)*4 + style
                code = "V" + bank(792 + index)
                letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[:groups]
                actor += [f"    Detail{index}:", f"        {code} {letters} 1;"]
                for group, letter in enumerate(letters):
                    model.append(f"    FrameIndex {code} {letter} 0 0")
                    for turn in range(8):
                        x, y = -turn*HEAD_CELL, -(group*4+style)*HEAD_CELL
                        sprites.append(f'Sprite "{code}{letter}{turn+1}", {HEAD_CELL}, {HEAD_CELL} '
                                       f'{{ Offset 36, 36 YScale 1.2 Patch "{PAINT}/d{identity}_{face}.png", {x}, {y} }}')
    for name, rows in [("textures", sprites), ("modeldef", model + ["}"]),
                       ("zs", actor + ["        Stop;", "    }", "}"])]:
        emit("caelum/data/face_details."+name, "\n".join(rows)+"\n", check)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    cli.add_argument("--sample", action="store_true")
    args = cli.parse_args()
    for female in (0, 1):
        for style in range(1, 5):
            emit(f"{FOLDER}/s{female}_{style}.png", texture(female, style), args.check)
    jobs = [(i, args.check, 1 if args.sample else 8) for i in range(14)]
    with ProcessPoolExecutor(5) as pool:
        result = []
        for row in pool.map(build, jobs):
            result.append(row)
            print("Face detail", *row, flush=True)
    if not args.sample:
        registry(result, args.check)
