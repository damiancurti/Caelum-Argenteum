"""Package the static cast, individual motion tracks and material programs into a review PK3."""

import json, zipfile, hashlib
import numpy as np
from sculpt import HERE, OUT, pack
from build import names, copies, animals
from wardrobe import OUTFITS
import sys
from anatomy import BIRDS, SKULL, IDENTITY

# Keep the original stations. The second bull is an alias, the worker is a human.
FAUNA = [73, 87] + [i for i, row in animals.items() if row["name"] != "-"]
assert len(set(FAUNA)) == len(FAUNA) == 32


def setup(target):
    records = []
    models = []
    declarations = []
    shaders = []
    root = "models/cast"
    atlas = pack.atlas
    with zipfile.ZipFile(target, "w") as z:

        def put(path, data):
            z.writestr(zipfile.ZipInfo(path), data)

        put("maps/MAROOM.wad", pack.room().replace(b"lightlevel=208", b"lightlevel=240"))
        for name, (_, _, path, digest) in atlas.items():
            data = (pack.ROOT / path).read_bytes()
            assert hashlib.sha256(data).hexdigest() == digest
            put(f"{root}/{name}.png", data)
        for i, title in enumerate(names, 1):
            base = copies.get(i, i)
            with np.load(OUT / "actors" / f"{base}.npz") as src:
                labels = src["label"].tolist()
                length = src["length"].tolist()
                tics = src["tics"].tolist()
                p = src["position"]
                m = src["matrices"][0, src["bone"]]
                p = np.einsum("nij,nj->ni", m[:, :3, :3], p) + m[:, :3, 3]
                pal = json.loads(str(src["palette"]))
                kind = animals.get(base, {}).get("kind")
                detail = IDENTITY.get(kind, kind) in SKULL or kind in BIRDS or kind == "caiman"
                if detail:
                    prefix = "head3" if kind == "teju" else "head"
                    mask = np.array([str(j).startswith(prefix) for j in src["joints"]])[src["bone"]]
                    head = p[mask]
            height = float(p[:, 2].max())
            width = 2 * float(np.linalg.norm(p[:, :2], axis=1).max())
            scale = min(66 / max(1, height), (106 if base in animals else 136) / width)
            records.append(
                dict(
                    id=i,
                    name=title,
                    base=base,
                    clips=labels,
                    length=length,
                    tics=tics,
                    eye=round(height * scale),
                    outfit=OUTFITS.get(i),
                    fauna=i in FAUNA,
                    detail=detail,
                    focus=[
                        round(float(v) * scale, 4)
                        for v in [
                            *((head.max(0) + head.min(0)) * 0.5),
                            max(np.ptp(head[:, 2]) * 1.57, np.ptp(head[:, :2], axis=0).max() * 1.12),
                        ]
                    ]
                    if detail
                    else [0] * 4,
                )
            )
            if base == i:
                put(f"{root}/c{i}.iqm", (OUT / "actors" / f"{i}.iqm").read_bytes())
            lunar = 92 <= i <= 105
            skin = i if lunar else base
            if base == i or lunar:
                if lunar:
                    for entry in pal.values():
                        l = sum(entry[0]) / 3
                        entry[0] = [l * 0.46 + 0.021, l * 0.74 + 0.058, l * 0.95 + 0.14]
                # GZDoom needs a separate opaque skin name per material program.
                # The shader replaces RGB. Bind the four large swatches just once.
                opaque = (
                    pack.ROOT / "src/models/caelum/inventory/ground_tiers/shields_buckler_shield2_spec.png"
                )
                put(f"{root}/s{i}.png", opaque.read_bytes())
                put(f"shaders/cast/s{i}.fp", pack.shader(pal))
                shaders.append(f'material texture "{root}/s{i}.png"\n{{')
                shaders.extend(f'    texture {k}Tex "{root}/{k}.png"' for k in atlas)
                shaders.append(f'    shader "shaders/cast/s{i}.fp"\n}}')
            total = sum(length)
            frames = "\n".join(
                f"    FrameIndex YW{j // 26:02} {chr(65 + j % 26)} 0 {j}" for j in range(total)
            )
            banks = " ".join(f"YW{j:02} A -1;" for j in range((total + 25) // 26))
            models.append(f"""Model CAExhibit1186_{i}
{{
    Path "{root}"
    DontCullBackFaces
    Model 0 "c{base}.iqm"
    Skin 0 "s{skin}.png"
    Animation 0 "c{base}.iqm"
{frames}
}}""")
            declarations.append(f"""class CAExhibit1186_{i} : Actor
{{
    Default {{ Height 70; Radius 18; Scale {scale:.7f}; +NOGRAVITY +NOINTERACTION }}
    States {{ Spawn: {banks} Stop; }}
}}""")
        script = (HERE / "room.zs").read_text("utf8").replace("@TOTAL@", str(len(records)))
        script = script.replace("@WARDROBE@", str(min(OUTFITS) - 1)).replace(
            "@ARMOR@", str(min(i for i, o in OUTFITS.items() if o["tier"]) - 1)
        )
        first = records[0]
        second = records[min(animals) - 1]
        for row in records:
            common = second if len(row["length"]) == 8 else first
            assert all(row[key] == common[key] for key in ["length", "tics", "clips"])
        for name, items in dict(
            ROLES=names,
            FAUNA=FAUNA,
            **{
                key: [round(r["focus"][j] * 1000) for r in records]
                for j, key in enumerate(("HX", "HY", "HZ", "HD"))
            },
            COUNTS=[len(row["length"]) for row in records],
            EYE=[row["eye"] for row in records],
            CLIPS=first["clips"] + second["clips"],
            LENGTH=first["length"] + second["length"],
            TICS=first["tics"] + second["tics"],
            FIRST=sum([np.cumsum([0] + r["length"][:-1]).tolist() for r in (first, second)], []),
        ).items():
            script = script.replace("@" + name + "@", json.dumps(items, ensure_ascii=False)[1:-1])
        assert "@" not in script
        put("ZSCRIPT", 'version "4.14.2"\n' + "\n".join(declarations) + "\n" + script)
        put("GLDEFS", "\n".join(shaders))
        put("MODELDEF", "\n".join(models))
        put(
            "MAPINFO",
            'gameinfo { AddEventHandlers="CACast1186" }\nmap MAROOM "Caelum - Elenco completo" { nointermission }\n',
        )
    return json.dumps(records, ensure_ascii=False, indent=1).encode("utf8")


if __name__ == "__main__":
    test = "--check" in sys.argv
    path = OUT / "elenco.pk3"
    index = OUT / "cast.json"
    if test:
        with (OUT / "repeat.pk3").open("wb") as temp:
            assert setup(temp) == index.read_bytes()

        def digest(p):
            with p.open("rb") as f:
                return hashlib.file_digest(f, "sha256").hexdigest()

        assert digest(OUT / "repeat.pk3") == digest(path)
    else:
        index.write_bytes(setup(path))
    print(len(names), "entries", path.stat().st_size, "bytes")
