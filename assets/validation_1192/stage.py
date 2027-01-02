"""Validate generated IQMs and assemble the private GZDoom weapon room."""

import hashlib, json, sys, zipfile
from rig import OUT, ROOT, HERE, LENGTHS, CAT, np
from sculpt import pack
from verify import decoded_tracks

PK3 = OUT / "armory.pk3"
SCALE = 0.34


def build(path):
    items = json.loads((OUT / "catalogue.json").read_bytes())
    report = ["number\tweapon\thands\tlevels\tframes\ttriangles\tmax_grip_drift_cm\tiqm_sha256"]
    actors, models, programs, contact, extents = [], [], [], [], []
    frames = sum(LENGTHS)
    links = "\n".join(f"FrameIndex FX{i // 26:02} {chr(i % 26 + 65)} 0 {i}" for i in range(frames))
    banks = " ".join(f"FX{i:02} A -1;" for i in range((frames + 25) // 26))
    with zipfile.ZipFile(path, "w") as z:

        def put(name, raw):
            z.writestr(zipfile.ZipInfo(name), raw)

        put("maps/MAROOM.wad", pack.room().replace(b"lightlevel=208", b"lightlevel=240"))
        for name, (_, _, source, digest) in pack.atlas.items():
            data = (ROOT / source).read_bytes()
            assert hashlib.sha256(data).hexdigest() == digest
            put("models/arms/" + name + ".png", data)
        skin = (
            ROOT / "src/models/caelum/inventory/ground_tiers/shields_buckler_shield2_spec.png"
        ).read_bytes()
        for j, item in enumerate(items):
            n = j + 1
            assert all(item[key] == value for key, value in CAT[j].items())
            stem = OUT / "actors" / str(n)
            blob = stem.with_suffix(".iqm").read_bytes()
            put(f"models/arms/a{n}.iqm", blob)
            with np.load(stem.with_suffix(".npz")) as a:
                points, bones, m = decoded_tracks(blob, a)
                reference = a["matrices"][:, :, :3]
                joints = list(a["joints"])
                assert np.max(abs(reference[:, :, :3, :3] - m[:, :, :3, :3])) < 0.0002
                assert np.max(abs(reference[:, :, :, 3] - m[:, :, :, 3])) < 0.02
                assert len(m) == frames
                hands = m[:, :, :, 3][:, [joints.index("hand." + side) for side in "RL"]]
                contact.extend(np.round(hands.ravel() * SCALE * 1000).astype(int).tolist())
                highest = 0
                width = 0
                drift = 0.0
                for side in range(2):
                    assert np.ptp(hands[:, side], axis=0).max() > 1.0
                if "weapon" in joints:
                    k = joints.index("weapon")
                    grip = m[:, k, :, :3].transpose(0, 2, 1) @ (
                        hands[:, : item["hands"]] - m[:, k, None, :, 3]
                    ).transpose(0, 2, 1)
                    drift = float(np.max(np.linalg.norm(grip - grip[:1], axis=1)))
                    assert drift < 0.025, (n, drift)
                for k, bone in enumerate(joints):
                    if bone not in ["weapon", "chain", "hand.R", "hand.L", "head"]:
                        continue
                    v = points[bones == k]
                    for block in np.array_split(m[:, k], 8):
                        posed = block[:, :, :3] @ v.T + block[:, :, 3:4]
                        highest = max(highest, posed[:, 2].max())
                        width = max(width, np.hypot(posed[:, 0], posed[:, 1]).max())
                        assert posed[:, 2].min() > -1, (n, bone, posed[:, 2].min())
                extents.extend(
                    [
                        round(100 * SCALE * max(highest * 1.26, width * 1.43)),
                        round(100 * SCALE * highest / 2.4),
                    ]
                )
                report.append(
                    f"{n}\t{item['key']}\t{item['hands'] if item['hands'] != 3 else 'pair'}\t{item['levels']}\t{frames}\t{len(a['faces'])}\t{drift:.6f}\t{hashlib.sha256(blob).hexdigest()}"
                )
            for level, paint in enumerate(item["paints"]):
                name = f"CAForged_{j}_{level}"
                short = f"w{n}_{level}"
                put(f"models/arms/{short}.png", skin)
                put(f"shaders/arms/{short}.fp", pack.shader(paint))
                mats = "\n".join(f'texture {key}Tex "models/arms/{key}.png"' for key in pack.atlas)
                programs.append(
                    f'material texture "models/arms/{short}.png"\n{{\n{mats}\nshader "shaders/arms/{short}.fp"\n}}'
                )
                actors.append(
                    f"class {name} : Actor {{ Default {{ +NOGRAVITY +NOINTERACTION Height 70; Radius 18; Scale {SCALE}; }} States {{Spawn: {banks} Stop;}} }}"
                )
                models.append(
                    f'Model {name}\n{{\nPath "models/arms"\nDontCullBackFaces\nModel 0 "a{n}.iqm"\nSkin 0 "{short}.png"\nAnimation 0 "a{n}.iqm"\n{links}\n}}'
                )
        text = (HERE / "room.zs").read_text("utf8")
        arrays = dict(
            CONTACT=contact,
            EXTENTS=extents,
            OFFSET=np.cumsum([0] + LENGTHS[:-1]).tolist(),
            LENGTH=LENGTHS,
            HANDS=[k["hands"] for k in items],
            TIERS=[k["levels"] for k in items],
            NAMES=[k["title"] for k in items],
        )
        for key, value in arrays.items():
            text = text.replace("@" + key + "@", json.dumps(value, ensure_ascii=False)[1:-1])
        for key, value in dict(
            COUNT=len(items),
            SAMPLES=frames,
            PERIOD=5,
            FIRST=next(i for i, k in enumerate(items) if k["key"] == "carbine"),
        ).items():
            text = text.replace("@" + key + "@", str(value))
        assert "@" not in text
        put("ZSCRIPT", 'version "4.14.2"\n' + "\n".join(actors) + "\n" + text)
        put("MODELDEF", "\n".join(models))
        put("GLDEFS", "\n".join(programs))
        put(
            "MAPINFO",
            'gameinfo { AddEventHandlers="CAWeaponStudy" }\nmap MAROOM "Caelum - Armas nuevas" { nointermission }\n',
        )
    print(
        len(items),
        "distinct models,",
        len(actors),
        "finishes,",
        len(items) * frames,
        "samples,",
        path.stat().st_size,
        "bytes",
        flush=True,
    )
    return ("\n".join(report) + "\n").encode()


if __name__ == "__main__":
    evidence = HERE / "evidence.tsv"
    if "--check" in sys.argv:
        check = OUT / "repeat.pk3"
        assert build(check) == evidence.read_bytes()
        assert (
            hashlib.file_digest(check.open("rb"), "sha256").digest()
            == hashlib.file_digest(PK3.open("rb"), "sha256").digest()
        )
    else:
        evidence.write_bytes(build(PK3))
