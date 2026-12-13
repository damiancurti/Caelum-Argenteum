"""Sculpt fourteen original modular player forms and bake their existing animation slots."""

import hashlib
import json
from functools import lru_cache
from io import BytesIO
from math import cos, sin, pi
import re
import numpy as np
from PIL import Image

from character_mesh_frames import ROOT, Surface, animate, animate_boot, animate_thigh, encode, rigid_track
from sculpted_character_art import Sculpt, paint, surfaces, inset_eye
import player_hair
import beast_appearance
import species_portraits
from wearable_helmet_fit import open_face, tuck
from sculpted_humanoid import FACE_PROFILES, figure, head, skull_profile

SRC = ROOT / "src"
OUT = SRC / "models/caelum/players"
REL = "models/caelum/players/"
CAT = json.loads((ROOT / "assets/generators/appearance_catalog.json").read_bytes())
FAMILIES = ("human", "caelith", "goblin", "wolf", "bear", "puma", "jaguar")


def shade(color, rgb):
    return tuple(np.uint8(np.clip(np.asarray(color) * rgb, 0, 255)))


def coat_palette(family, color):
    ratio = {"bear": 0.66, "wolf": 0.67, "puma": 0.76, "jaguar": 0.66}.get(family, 0.73)
    return {
        "fur": color,
        "furshade": shade(color, ratio),
        "furcream": tuple(np.uint8(np.array(color) * 0.46 + [116, 107, 91])),
        "skin": color,
        "lip": shade(color, 0.66),
        "cheek": shade(color, 0.88),
        "ear": shade(color, [0.93, 0.79, 0.78]),
        "nose": (61, 48, 43),
        "iris": (158, 139, 84),
    }


def animal_head(family, female):
    m = Sculpt()
    j = "head"
    canine = family == "wolf"
    bear = family == "bear"
    width = beast_appearance.DESIGN["species"][family]["width"] * (0.95 if female else 1.0)
    length = {"wolf": 19.7, "bear": 17.4, "puma": 14.6, "jaguar": 15.4}[family]
    m.loft(
        j,
        "fur",
        [
            (137.5, -1, 0, 6.4, 7.0),
            (141, -1, 0, 7.1, 8.5),
            (146, -1, 0, 8.3, width * 0.92),
            (152, -1, 0, 8.9, width * 0.96),
        ],
        18,
    )
    skull = [(146,3,0,6.7,width*0.55),(149.5,2,0,9.4,width*0.84),
             (154.2,0.8,0,10.7,width),(159,-0.3,0,11.3,width*1.03),
             (163.5,-1.2,0,10.25,width*0.98),(166.5,-1.8,0,8.0,width*0.80),
             (168,-2.2,0,3.7,width*0.43)]
    def hollow(angle,z):
        return 2.8*np.exp(-((abs(angle)-0.81)/0.27)**4-((z-159.15)/1.78)**4)
    def carve(x,y,z,t):
        angle=(t+pi)%(2*pi)-pi
        depth=hollow(angle,z)
        return x-depth*cos(t),y-depth*sin(t),z
    fine=[]
    for a,b in zip(skull,skull[1:]):
        steps=8 if 153<a[0]<161 else 1
        fine.extend([tuple(v+(w-v)*k/steps for v,w in zip(a,b)) for k in range(steps)])
    m.loft(j,"fur",[*fine,skull[-1]],76,sculpt=carve)
    if family == "jaguar":
        # Place rosettes in skull coordinates, preserving their shape in profile.
        levels = [
            (146, 3, 6.7, 0.55),
            (149.5, 2, 9.4, 0.84),
            (154.2, 0.8, 10.7, 1),
            (159, -0.3, 11.3, 1.03),
            (163.5, -1.2, 10.25, 0.98),
            (166.5, -1.8, 8, 0.80),
            (168, -2.2, 3.7, 0.43),
        ]

        def coat(t, z):
            _, cx, rx, ry = [np.interp(z, [v[0] for v in levels], [v[k] for v in levels]) for k in range(4)]
            return (cx + (rx + 0.12) * cos(t), (width * ry + 0.15) * sin(t), z)

        for row, (z0, count) in enumerate(((153.3, 12), (157.0, 14), (161.8, 14), (165, 10))):
            for i in range(count):
                t = (i + 0.45 * (row % 2)) * 2 * pi / count
                if cos(t) > 0.67 and z0 < 160:
                    continue
                for angle, span in ((0.15, 2.32), (3.25, 1.55)):
                    arc = []
                    for a in np.linspace(angle, angle + span, 5):
                        angle_t = t + (0.095 + 0.019 * (i % 2)) * cos(a)
                        z = z0 + (1.11 + 0.20 * (i % 3)) * sin(a)
                        arc.append((*coat(angle_t, z), 0.35, 0.32))
                    m.sweep(j, "mark", arc, 6)
    m.sweep(
        j,
        "fur",
        [
            (5, 0, 157, width * 0.65, 5.5),
            (9, 0, 155.9, width * 0.59, 4.6),
            (length - 4, 0, 154.3, width * (0.42 if canine else 0.53), 3.8),
            (length - 0.9, 0, 153.9, 3.35, 2.45),
        ],
        14,
    )
    m.sweep(
        j,
        "furcream",
        [
            (4.8, 0, 149.6, width * 0.56, 3.1),
            (10, 0, 148.95, width * 0.49, 2.6),
            (length - 1.2, 0, 150.55, 3.1, 1.7),
        ],
        13,
    )
    m.sweep(
        j,
        "lip",
        [
            (9, 0, 149.8, width * 0.51, 0.88),
            (length - 3.6, 0, 150.1, 3.9, 0.92),
            (length - 0.9, 0, 151.0, 2.7, 0.52),
        ],
        12,
    )
    for side in (-1, 1):
        s = side
        m.oval(j, "furcream", (length - 4, s * 2.75, 152.2), (4.2, 3.4, 2.45), 12, 8)
        if not bear:
            for n in range(3):
                m.oval(
                    j,
                    "mark",
                    (length - 3.6 + n * 0.63, s * (5.43 - n * 0.20), 152.75 - n * 0.35),
                    (0.34, 0.3, 0.27),
                    7,
                    4,
                )

        # Eyes follow the actual elliptical skull in both frontal and side views.
        # A narrow lid rim and the bridge of the muzzle cover the orbital edges.
        def orbit(t, h, lift=0.12):
            levels = ((154.2, 0.8, 10.7, 1.0), (159, -0.3, 11.3, 1.03), (163.5, -1.2, 10.25, 0.98))
            z = 159.15 + h
            _, cx, rx, ry = [np.interp(z, [v[0] for v in levels], [v[k] for v in levels]) for k in range(4)]
            angle = 0.81 + t
            lift -= hollow(angle,z)
            return cx + (rx + lift) * cos(angle), s * (width * ry + lift) * sin(angle), z

        def cornea(u,v):
            t,h=0.235*u,1.03*v
            depth=hollow(0.81+t,159.15+h)-1.30-0.20*(u*u+v*v)
            return orbit(t,h,depth)
        inset_eye(m,cornea,lambda u,v:orbit(0.235*u,1.03*v,0.18),
                  np.array([cos(0.81),s*sin(0.81),0]),"furshade","iris","iris")
        if canine:
            m.patch(
                j,
                "furshade",
                [(1, s * 4.8, 165), (-3, s * 7.6, 177.6), (-5.0, s * 11.2, 166.5), (-2.5, s * 10, 162.2)],
                (1.4, s * 7.9, 167.1),
            )
            m.patch(
                j,
                "ear",
                [(1.4, s * 5.9, 165.8), (-2.3, s * 7.9, 174.3), (-2.1, s * 9.7, 166.2)],
                (0.9, s * 7.9, 167.6),
            )
        else:
            er = 4 if bear else 3.7 if family == "puma" else 3.45
            ex = -4.1
            ey = width * 0.77
            ez = 166.4
            rings = []
            for x, scale in [
                (ex - 1, 0.70),
                (ex, 1),
                (ex + 1.45, 0.93),
                (ex + 1.9, 0.76),
                (ex + 0.6, 0.43),
                (ex + 0.2, 0.06),
            ]:
                rings.append(
                    [
                        (
                            x - 0.65 * sin(t),
                            s
                            * (
                                ey
                                + er
                                * scale
                                * cos(t)
                                * (1 - 0.32 * max(0, sin(t)) if family == "puma" else 1)
                                + 0.6 * sin(t)
                            ),
                            ez + er * (1.62 if family == "puma" else 1.13) * scale * sin(t),
                        )
                        for t in np.arange(14) * 2 * pi / 14
                    ]
                )
            m.rings(j, "furshade", rings[:3])
            m.rings(j, "ear", rings[2:])
        if canine or bear:
            for k in range(3):
                m.patch(
                    j,
                    "furshade" if k == 1 else "fur",
                    [
                        (-2, s * (width - 2), 158 - k * 2),
                        (2, s * (width - 0.5), 156 - k * 2),
                        (-5 - k, s * (width + 2 - k * 0.4), 148 - k * 1.5),
                        (-6, s * (width - 0.9), 153 - k * 2),
                    ],
                    (-2, s * (width + 1), 155 - k * 2),
                )
    m.loft(
        j,
        "nose",
        [
            (152.1, length - 0.25, 0, 1.35, 1.4),
            (153.0, length + 0.15, 0, 2.15, 3.25),
            (155.1, length + 0.1, 0, 2.0, 3.55),
            (155.8, length - 0.2, 0, 1.45, 2.25),
        ],
        12,
        power=0.75,
    )
    return m


def hair(index, style):
    m = Sculpt()
    female = bool(index % 2)
    goblin = index // 2 == 2
    width = (8.55 if female else 9.15) * (1.14 if goblin else 1.0)
    # Hair is shared by four interchangeable heads. Fit the cap to the
    # widest selectable skull at each level, including the rear of the crown.
    skull = np.array(skull_profile(width * 1.06, 0.8))

    profile = player_hair.PROFILES[style]
    crown = profile["crown"]

    def hairline(t):
        degrees = abs((t + pi) % (2 * pi) - pi) * 180 / pi
        front = np.interp(
            degrees,
            [0, 29, 48, 69, 87, 100, 122, 151, 180],
            [161.9, 161.7, 159.6, 155.7, 158.1, 156.6, 152.8, 151.4, 151.0],
        )
        if profile.get("cut") in ("crop","bun","tail"):
            return front+2.04*max(0,cos(t))+.9
        parted = style in (1, 3)
        fringe = .56 * sin(t*3 + .4) + .30*cos(7*t+style)
        return front + (fringe + (.42 if not parted else 1.42 + 1.27*cos(2*t)))*max(0, cos(t))

    long = profile["length"]

    def shell(t, z):
        # The cap extends down the nape; the combed highlights follow its surface.
        ref = np.clip(z, 155, 170.1)
        cx, rx, ry = [np.interp(ref, skull[:, 0], skull[:, k]) for k in (1, 3, 4)]
        if z < 155:
            drop = min(1, (155 - z) / 15)
            cx -= 1.05 * drop
            rx += 0.58 * drop
            ry += 0.45 * drop
        c, s = cos(t), sin(t)
        curl = (0.13 * cos(12 * t + (z - 157) * 0.13) + 0.08 * sin(6 * t)) * min(1, max(0, (170.1 - z) / 3))
        thickness = 1.05 + curl + 0.4 * max(0, -c)
        if profile.get("cut")=="crop":
            thickness *= .61
        rx += thickness
        ry += thickness
        if z >= 165:
            # A single elliptical dome bridges the flat top of the skull.
            u = (z - 159.0) / (170.1 + crown - 159.0)
            dome = max(0, 1 - u * u) ** 0.5
            envelope_x = 12.3 * dome
            envelope_y = (width * 1.06 + 2.05) * dome
            if z <= 170.1:
                rx = max(rx, envelope_x)
                ry = max(ry, envelope_y)
            else:
                rx, ry = envelope_x, envelope_y
            cx -= 0.32 * max(0, u - 0.5)
        return (cx + rx * np.sign(c) * abs(c) ** 0.86, ry * np.sign(s) * abs(s) ** 0.86, z)

    def hem(t):
        side = np.clip((.28 - cos(t)) / .73, 0, 1)
        side = side*side*(3 - 2*side)
        return hairline(t) - long * side + side * .72 * cos(9*t + .8*style) + .16*cos(17*t+.3)

    player_hair.build_locks(m, style, shell, hem)
    return m


@lru_cache(maxsize=None)
def socket(joint):
    basis = np.vstack([np.zeros(3), np.eye(3)])
    frames = rigid_track(basis, joint)
    return frames[:, 0], frames[:, 1:] - frames[:, :1]


def follow(points, joint):
    offset, basis = socket(joint)
    return np.einsum("vi,fij->fvj", points, basis) + offset[:, None]


def main(trousers_only=False, heads_only=False, hair_only=False, additions_only=False, species_only=False):
    output = {}
    provenance = ROOT / "assets/source/art/player_families_903/PROVENANCE.json"
    (OUT/"tuck").mkdir(exist_ok=True)
    (OUT/"open").mkdir(exist_ok=True)

    def emit(name, blob):
        if heads_only and not (name.split("/")[-1].startswith("head") and name.endswith(".md3")):
            return
        if species_only and not (name.split("/")[-1].startswith(("head","mane")) and name.endswith(".md3")):
            return
        path = OUT / name
        path.write_bytes(blob)
        output[path.relative_to(ROOT).as_posix()] = hashlib.sha256(blob).hexdigest()

    heights = [
        int(v)
        for v in re.search(
            r"heights\[\] = \{([^}]+)", (SRC / "caelum/character/CaelumAppearanceRegistry.zs").read_text()
        )[1].split(",")
    ]
    for i in range(2 if species_only else 0, 6 if heads_only or hair_only else 14):
        family = FAMILIES[i // 2]
        female = bool(i % 2)
        factor = heights[2 * i] / 170

        def fit(part):
            coords = part.vertices.copy()
            if family == "goblin":
                # Pombero's compact leg-to-trunk ratio and broad ribcage.
                z = coords[:, 2]
                compression = np.interp(z, [0, 52, 96, 140, 170], [0, 47, 88, 138, 170]) - z
                socket_weight = np.clip((25 - np.abs(coords[:, 1])) / 8, 0, 1)
                coords[:, 2] += compression * socket_weight
                coords[:, 0] *= 1 + 0.075 * socket_weight
            if part.joint == "head":
                # Cranial mass, muzzle angle and the broad lateral ear are especially
                # important to the Pombero silhouette. Keep the neck in its collar.
                if family == "goblin":
                    z = coords[:, 2].copy()
                    w = np.clip((z - 142) / 10, 0, 1)
                    coords[:, 1] *= 1 + w * 0.26
                    coords[:, 0] *= 1 + w * (0.21 if female else 0.25)
                    coords[:, 0] += w * 1.4
                elif family in ("human", "caelith") and female:
                    w = np.clip((159 - coords[:, 2]) / 10, 0, 1) * np.clip((coords[:, 2] - 144) / 5, 0, 1)
                    coords[:, 1] *= 1 - w * 0.08
            return coords * factor

        def body_motion(part):
            coords = fit(part)
            if part.joint.startswith("hand"):
                return follow(coords, "left_hand" if part.joint == "hand1" else "right_hand")
            if slot == "trousers" and part.joint.startswith("thigh"):
                return animate_thigh(coords)
            return animate_boot(coords) if slot == "boots" else animate(coords)

        def head_motion(part):
            return follow(fit(part), "face")

        def emit_head(key, model):
            texture = REL + (f"head{i}_0" if key.startswith("mane") else key) + "_0.png"
            # Give each cornea its own MD3 surface. Lids stay with the face mesh.
            groups = [[piece for piece in model.parts if not piece.eye]]
            for side in (-1, 1):
                eye = [piece for piece in model.parts if piece.eye and side*piece.vertices[:, 1].mean() > 0]
                if eye:
                    groups.append(eye)

            mapping = {}
            if i>=2 and key.startswith(("head", "mane")):
                mapping["mapping"] = species_portraits.registration(model, i, key)

            def mesh(transform):
                if key.startswith("hair"):
                    return [player_hair.surface(model, texture, transform)]
                return [surface for group in groups for surface in surfaces(group, texture, transform, **mapping)]

            emit(key+".md3", encode(key, mesh(head_motion)))
            def covered(part):
                return follow(tuck(fit(part), i//2), "face")
            emit("tuck/"+key+".md3", encode(key, mesh(covered)))
            if key.startswith("head"):
                def uncovered_face(part):
                    return follow(open_face(fit(part), i//2), "face")
                emit("open/"+key+".md3", encode(key, mesh(uncovered_face)))

        if i < 6 and not (heads_only or trousers_only or species_only):
            for style in range(4 if additions_only else 0, len(player_hair.PROFILES)):
                key = f"hair{i}_{style}"
                emit_head(key, hair(i, style))
                for number, color in enumerate(CAT["hair_colors"]):
                    emit(f"{key}_{number}.png", player_hair.paint(style, tuple(color["rgb"])))
        if i>=6 and not trousers_only:
            for style in range(1,len(beast_appearance.DESIGN["coats"])):
                emit_head(f"mane{i}_{style}", beast_appearance.coat(family, female, style))
        if hair_only:
            print(i, family, "hair", flush=True)
            continue

        parts = figure(family, female)
        if trousers_only:
            slot = "trousers"
            shader = REL + f"b{i}.png"
            emit(f"b{i}_trousers.md3", encode(f"{family} trousers", surfaces(parts[slot].parts, shader, body_motion)))
            continue
        cloth = {
            "human": (165, 149, 119),
            "caelith": (165, 165, 144),
            "goblin": (160, 139, 104),
            "wolf": (155, 151, 132),
            "bear": (152, 136, 112),
            "puma": (173, 157, 129),
            "jaguar": (162, 145, 122),
        }[family]
        material = {
            "cloth": cloth,
            "pants": (69, 66, 61),
            "sash": (115, 52, 42),
            "trim": shade(cloth, 1.13),
            "seam": shade(cloth, 0.71),
        }
        if not (additions_only or species_only):
            emit(f"b{i}.png", paint(material))
        for slot, m in (() if additions_only or species_only else parts.items()):
            shader = REL + ("hskin0.png" if slot == "hands" else f"b{i}.png")
            emit(f"b{i}_{slot}.md3", encode(f"{family} {slot}", surfaces(m.parts, shader, body_motion)))
        first = (4 if i<6 else 1) if additions_only else 0
        for variant in range(first, len(FACE_PROFILES["proportions"]) if i<6 else len(beast_appearance.DESIGN["faces"])):
            if i < 6:
                m = head(family, female, variant, player=True)
                if family == "caelith":
                    for s in (-1, 1):
                        m.patch(
                            "head",
                            "skin",
                            [
                                (0, s * 8.1, 161),
                                (-3, s * 13.8, 164),
                                (-6.5, s * 19.3, 168),
                                (-4.2, s * 13.5, 158.7),
                                (-1, s * 8.85, 154.8),
                            ],
                            (1, s * 12.4, 160.3),
                        )
                        m.patch(
                            "head",
                            "ear",
                            [(0.5, s * 9.3, 160), (-4.6, s * 16.7, 165), (-1.6, s * 12.3, 158.7)],
                            (0.7, s * 11.6, 160.7),
                        )
            else:
                m = beast_appearance.sculpt(animal_head(family, female), variant)
            key = f"head{i}_{variant}"
            emit_head(key, m)
            if species_only:
                continue
            for tone in range(3):
                if i >= 6:
                    col = shade(CAT["world_fur_hand_tones"][(i - 6) // 2], CAT["fur_multipliers"][tone])
                    palette = coat_palette(family, col)
                else:
                    col = CAT["caelith_tones" if family == "caelith" else "skin_tones"][tone]
                    palette = {
                        "skin": col,
                        "cheek": shade(col, [0.95, 0.84, 0.82]),
                        "ear": shade(col, [0.97, 0.78, 0.76]),
                        "lip": shade(col, [0.84, 0.69, 0.72]),
                        "brow": shade(col, .43 + .39*FACE_PROFILES["proportions"][variant]["age"]),
                    }
                emit(f"{key}_{tone}.png", paint(palette))
        print(i, family, flush=True)
    if trousers_only or heads_only or hair_only or additions_only or species_only:
        data = json.loads(provenance.read_bytes())
        data["sha256"].update(output)
        provenance.write_bytes((json.dumps(data, indent=2) + "\n").encode())
        return
    tones = (
        CAT["skin_tones"]
        + CAT["caelith_tones"]
        + [shade(col, m) for col in CAT["world_fur_hand_tones"] for m in CAT["fur_multipliers"]]
    )
    for i, col in enumerate(tones):
        emit(f"hskin{i}.png", paint({"skin": col}))
    # Preserve the hidden sprite bridge relied on by the modular renderer.
    blank = Surface(np.zeros((1, 3, 3)), np.array([[0, 1, 2]]), np.zeros((3, 2)), REL + "invisible.png")
    emit("conceal.md3", encode("head sprite bridge", [blank]))
    transparent = BytesIO()
    Image.new("RGBA", (2, 2)).save(transparent, "PNG")
    emit("invisible.png", transparent.getvalue())
    data = {
        "issue": 917,
        "previous_issue": 903,
        "references": {
            "humanoid": "assets/source/art/witch_figures_817",
            "goblin_only": "assets/source/art/pombero_455",
            "identity_and_outfits": "assets/source/art/modular_proposals_736/REVIEW.json",
        },
        "geometry": "Original modular three-dimensional sculpts. Faces use geometry for head planes, eye openings, nose, mouth, ears and hair. The skin projections are registered in ADULT_STUDY.json and SPECIES_STUDY.json.",
        "motion": "33 existing player poses, retargeted to the retained Domingo reference motion and hand sockets.",
        "generator": "assets/generators/generate_player_families.py",
        "sha256": output,
    }
    provenance.write_bytes(
        (json.dumps(data, indent=2) + "\n").encode()
    )


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    subset = parser.add_mutually_exclusive_group()
    subset.add_argument("--trousers-only", action="store_true", help="Rebake only the leg surfaces and their hashes")
    subset.add_argument("--heads-only", action="store_true", help="Update the six humanoid head families and their hashes")
    subset.add_argument("--hair-only", action="store_true", help="Rebuild only the fitted hair and its six color variants")
    subset.add_argument("--additions-only", action="store_true", help="Bake the expanded player choices only")
    subset.add_argument("--species-only", action="store_true", help="Rebind nonhuman face and coat textures")
    args = parser.parse_args()
    main(args.trousers_only, args.heads_only, args.hair_only, args.additions_only, args.species_only)
