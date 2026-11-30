"""Reduce the synchronized troop runs to reproducible visual sheets and a compact evidence record."""

import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from PIL import Image, ImageDraw
from bindings import check
from native import TYPES, POSES, jobs


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def mask_bounds(path):
    image = Image.open(path).convert("RGB")
    w, h = image.size
    rgb = np.asarray(image).astype("int16")
    r, g, b = rgb.transpose(2, 0, 1)
    m = (
        ((g > 95) & (g > 1.75 * r) & (g > 1.75 * b))
        | ((r > 90) & (b > 90) & (r > 2 * g) & (b > 2 * g))
        | ((g > 95) & (b > 95) & (g > 2 * r) & (b > 2 * r))
    )
    y, x = np.nonzero(m)
    pick = (x > w * 0.31) & (x < w * 0.73) & (y > h * 0.19) & (y < h * 0.83)
    return [
        int(x[pick].min()),
        int(y[pick].min()),
        int(x[pick].max()),
        int(y[pick].max()),
    ]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for n in ("game", "geometry", "marker", "normal", "out"):
        p.add_argument(n, type=Path)
    p.add_argument("--overlay", type=Path)
    p.add_argument("--hall", type=Path)
    p.add_argument("--marked-game", type=Path)
    p.add_argument("--marked-overlay", type=Path)
    p.add_argument("--retry-log", type=Path)
    a = p.parse_args()
    a.out.mkdir(exist_ok=True, parents=True)
    with ZipFile(a.game) as z:
        replacement = {}
        if a.overlay:
            with ZipFile(a.overlay) as add:
                replacement = {n: add.read(n) for n in add.namelist()}
        binding = check(lambda n: replacement[n] if n in replacement else z.read(n))
    marker = json.loads((a.marker / "native.json").read_bytes())
    normal = json.loads((a.normal / "native.json").read_bytes())
    g = json.loads((a.geometry / "geometry.json").read_bytes())
    assert len(marker) == len(normal)
    stats = {}
    jpg = {}
    for r, c in zip(marker, normal):
        for k in ("actor", "subject", "pose", "angle", "sprite", "frame"):
            assert r[k] == c[k], (r, c)
        i = TYPES.index(r["subject"])
        j = POSES.index(r["pose"])
        angle = int(r["angle"] != 0)
        spr = "V9G" + str(i) if i < 4 else r["sprite"].upper()
        model, frame = binding[r["actor"] + "/" + spr + "/" + chr(65 + r["frame"])]
        weapon = "rifle" if model.endswith("_rifle.md3") else "blade"
        assert weapon == ("rifle" if ((4 <= j <= 8 or j == 13) or i == 6) else "blade")
        data = stats.setdefault(
            r["subject"],
            {
                "poses": {},
                "marker_pixels": {"rifle": 0, "blade": 0},
                "wrong_weapon_pixels_peak": 0,
            },
        )
        info = data["poses"].setdefault(
            r["pose"], {"mesh": model, "mesh_frame": frame, "views": []}
        )
        info["views"].append(r["angle"])
        pix = r["pixels"]
        data["marker_pixels"][weapon] += pix[2 if weapon == "rifle" else 1]
        data["wrong_weapon_pixels_peak"] = max(
            data["wrong_weapon_pixels_peak"], pix[1 if weapon == "rifle" else 2]
        )
        assert pix[1 if weapon == "rifle" else 2] < 30, (i, j, angle, pix)
        name = f"v{i}-{j}-{angle}.png"
        jpg[(i, j, angle)] = (a.normal / name, mask_bounds(a.marker / name))
    for info in stats.values():
        assert max(info["marker_pixels"].values()) > 200
    for role, columns in (
        ("identity", [(0, 0), (0, 1), (1, 1), (2, 0), (2, 1), (5, 1), (7, 1), (8, 1)]),
        ("falls", [(9, 1), (10, 0), (10, 1), (11, 1), (12, 0), (12, 1)]),
    ):
        left = 95
        cw = 155
        ch = 179
        out = Image.new("RGB", (left + len(columns) * cw, 28 + 7 * ch), (22, 23, 28))
        d = ImageDraw.Draw(out)
        for k, (j, v) in enumerate(columns):
            d.text(
                (left + k * cw + 4, 4),
                POSES[j] + (" / front" if not v else " / side"),
                fill="white",
            )
        for i, subject in enumerate(TYPES):
            d.text((3, 90 + i * ch), subject, fill="white")
            for k, (j, v) in enumerate(columns):
                if (i, j, v) not in jpg:
                    continue
                path, bb = jpg[i, j, v]
                im = Image.open(path).convert("RGB")
                # A fixed frame per actor and angle retains the relative height of the collapse.
                bounds = np.array(
                    [
                        b
                        for (m, n, angle), (p, b) in jpg.items()
                        if m == i and angle == v
                    ]
                )
                lx, ty = bounds[:, :2].min(0) - 10
                rx, by = bounds[:, 2:].max(0) + 10
                im = im.crop((int(lx), int(ty), int(rx), int(by)))
                im.thumbnail((cw - 4, ch - 4))
                out.paste(im, (left + k * cw + (cw - im.width) // 2, 28 + i * ch))
        out.save(a.out / (role + ".jpg"), quality=93)
    report = {
        "release": a.game.parent.name,
        "release_sha256": next(
            line.split()[0]
            for line in (a.game.parent / "SHA256SUMS.txt").read_text().splitlines()
            if "caelum_argenteum.ipk3" in line
        ),
        "overlay_sha256": sha(a.overlay) if a.overlay else None,
        "engine": "GZDoom 4.14.2, Vulkan, RTX 3070 Ti, 1520 x 825, -nosound",
        "method": "Spawn each production class; let PostBeginPlay initialize attributes and inventory; hold its real state in the fixture. The production carbine presentation API and saved guard wardrobe select the sprite. A binary UI stamp verifies class, pose and view in the actual framebuffer. The marked run encodes each skin and its blade / rifle / shield regions; the natural-color run uses exactly the same body geometry and poses.",
        "rendered_views_per_pass": len(marker),
        "actor_class_count": len({r["actor"] for r in marker}),
        "total_frame_bindings": len(binding),
        "software_aliases_checked": 96,
        "meshes": {
            n: {
                "triangles": s["triangles"],
                "frames": s["frame_count"],
                "surfaces": s["surfaces"],
                "zero_area_peak": max(s["zero_area_per_frame"]),
                "max_eye_motion_residual": s["max_eye_motion_residual"],
                "eyes": s["eyes"],
            }
            for n, s in g.items()
        },
        "native": stats,
    }
    if a.marked_game:
        paths = [
            "caelum/data/port_troops.modeldef",
            "graphics/caelum/troop-death.textures",
            "caelum/world/CaelumPortDefender.zs",
            "caelum/equipment/CaelumRangedRules.zs",
            "caelum/world/CaelumCompanions.zs",
            "caelum/actors/CaelumTravelBandit.zs",
            "caelum/data/CaelumPortWardrobeData.zs",
        ]
        repl = {}
        if a.marked_overlay:
            with ZipFile(a.marked_overlay) as overlay:
                repl = {n: overlay.read(n) for n in overlay.namelist()}
        with ZipFile(a.game) as final, ZipFile(a.marked_game) as before:
            paths += [
                n for n in final.namelist() if n.startswith("models/caelum/troops/")
            ]
            for n in paths:
                content = repl[n] if n in repl else before.read(n)
                assert final.read(n) == content or (
                    not n.endswith((".md3", ".png"))
                    and final.read(n).replace(b"\r\n", b"\n")
                    == content.replace(b"\r\n", b"\n")
                ), n
        report["marked_run"] = {
            "release": a.marked_game.parent.name,
            "release_sha256": next(
                line.split()[0]
                for line in (a.marked_game.parent / "SHA256SUMS.txt")
                .read_text()
                .splitlines()
                if "caelum_argenteum.ipk3" in line
            ),
            "overlay_sha256": sha(a.marked_overlay) if a.marked_overlay else None,
            "matched_final_runtime_resources": len(paths),
        }
    if a.retry_log:
        log = a.retry_log.read_text(errors="replace")
        assert "CA985_FRAME 5 11 CaelumTravelBandit DOMI 22 0" in log
        report["framebuffer_retry"] = (
            "The late-presented side view of the machete bandit at impact failed its encoded pose stamp and was reacquired in the final packaged game. Its actor, DOMI W, native height and visual stamp were verified in the retake."
        )
    if a.hall:
        hall = json.loads(a.hall.read_bytes())
        assert (
            hall["performers"] == 107
            and hall["troop_shortcut"] == [82, 83, 84, 85]
            and hall["guard_faces"] == [1, 2, 3, 0]
        )
        report["hall"] = {
            "record": a.hall.as_posix(),
            "fixture_sha256": hall["fixture_sha256"],
            "present": hall["performers"],
            "G": hall["troop_shortcut"],
            "F": hall["guard_faces"],
        }
    (a.out / "results.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
