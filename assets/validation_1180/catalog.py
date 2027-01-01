"""Trace the review roster to the actual model bindings and companion files."""

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SRC = ROOT / "src"
OUT = ROOT / "build/roster1180"
sys.path.insert(0, str(HERE.parent / "validation_animation_hall"))
import room


def read(f):
    return f.read_text("utf8")


def expand(f):
    return re.sub(r'(?im)^#include\s+"([^"]+\.modeldef)"', lambda m: expand(SRC / m[1]), read(f))


def index():
    data = defaultdict(dict)
    for kind, block in re.findall(
        r"(?is)\bmodel\s+(\w+)\s*\{([^}]+)\}",
        expand(SRC / "MODELDEF") + "\n" + "\n".join(room.bindings(i) for i in range(14)),
    ):
        if not ('.md3"' in block.lower() or '.iqm"' in block.lower()):
            continue
        path = ""
        slots = {}
        for m in re.finditer(
            r'(?i)\b(?:path\s+"([^"]+)"|model\s+(\d+)\s+"([^"]+)"|frameindex\s+(\S+)\s+(\S+)\s+(\d+)\s+(-?\d+))',
            block,
        ):
            if m[1]:
                path = m[1].strip("/") + "/"
            elif m[2]:
                slots[int(m[2])] = (path + m[3]).lower()
            elif int(m[7]) >= 0 and int(m[6]) in slots:
                for letter in m[5]:
                    data[kind][m[4].upper(), letter.upper(), int(m[6])] = slots[int(m[6])], int(m[7])
    return data


def mapped(i, actor):
    if i <= 14:
        return "HallForm" + str(i - 1)
    if 92 <= i <= 105:
        return "HallForm" + str([0, 1, 4, 5, 2, 3, 6, 7, 8, 9, 10, 11, 12, 13][i - 92])
    if i in (33, 86, 89, 90):
        return "CaelumZupayColossus"
    if i in (87, 88):
        return "CaelumBullModelBody"
    if i == 91:
        return "CaelumAutomatonModelBody"
    return actor


def stations(data):
    for i, (actor, title) in enumerate(room.roster(), 1):
        kind = mapped(i, actor)
        yield i, actor, title, kind, data[kind]


PROFILES = json.loads(read(HERE / "profiles.json"))
FOLK = {n: group for group, ids in PROFILES["folklore"].items() for n in ids}
assert sorted(FOLK) == list(range(1, 59))


def profile(i):
    if 15 <= i <= 72:
        return FOLK[i - 14]
    if i == 107:
        return "plume"
    if i in (73, 87, 88):
        return "fur"
    if i == 91:
        return "iron"
    if i in (86, 89, 90):
        return "horn"
    return "cloth"


def material(path, part, skin, base):
    key = Path(path).stem.lower()
    part = part.lower()
    face = Path(skin).stem.lower()
    if "iris" in part or face in {"iris", "pupil", "eyes"}:
        return "eye"
    if part.startswith("face") or key.startswith("head") or face.startswith("head") or key == "face":
        return "fur" if re.match(r"head(?:[6-9]|1[0-3])_", face or key) else "skin"
    if any(v.startswith(("hair", "mane")) for v in [face, key]):
        return "hair"
    if key in ("armor", "weapon", "shield") or "/gear/" in path or "/gear/" in skin:
        return "iron"
    if key.endswith(("belt", "boots", "gloves")):
        return "leather"
    if key.endswith("hands") or face.startswith(("hskin", "expression", "hands", "king")):
        return "skin"
    return base


def jobs(data):
    result = {}
    for i, actor, title, kind, frames in stations(data):
        for path, f in frames.values():
            result.setdefault(path, profile(i))
    # Include production aliases and the companion fauna outside the rehearsal hall.
    for k, records in data.items():
        if k.startswith(("CaelumWild", "CaelumDomestic", "CaelumPassive")) or k in (
            "CaelumPortCommander",
            "CaelumScheduledWorker",
            "CaelumHuntPalomo",
            "CaelumRidingHorse",
            "CaelumWardrobePilotBody",
            "CaelumRamTrialOperator",
            "CaelumStandalonePlayer",
            "CaelumPlayer",
            "CaelumDomingoPilotPlayer",
            "CaelumAppearanceHead",
        ):
            for path, f in records.values():
                if not path.endswith(".md3"):
                    continue
                style = "cloth"
                if k.startswith(("CaelumWild", "CaelumDomestic", "CaelumRiding")):
                    style = (
                        "plume"
                        if any(
                            t in k
                            for t in ("Condor", "Hornero", "Rhea", "Chicken", "Rooster", "Duck", "Pigeon")
                        )
                        else "scale"
                        if "Caiman" in k
                        else "fur"
                    )
                if k == "CaelumPortCommander":
                    style = "horn"
                result.setdefault(path, style)
    for prefix in (
        "players",
        "actions",
        "portraits/players",
        "portraits/actions",
        "rig/players",
        "social/players",
        "rig/town",
    ):
        for p in sorted((SRC / "models/caelum" / prefix).glob("*")):
            if p.suffix.lower() not in {".md3", ".iqm"} or p.name == "work.iqm":
                continue
            result.setdefault(p.relative_to(SRC).as_posix(), "cloth")
    return result


def companions(data):
    main = jobs(data)
    result = {}
    for group in (
        "players",
        "actions",
        "portraits",
        "rig/players",
        "characters",
        "social",
        "held",
        "rig/held",
    ):
        for p in sorted((SRC / "models/caelum" / group).rglob("*")):
            if p.suffix not in (".iqm", ".md3") or p.name == "motion.iqm" or "gear" in p.parts:
                continue
            name = p.relative_to(SRC).as_posix()
            if name in main:
                continue
            if group == "social" and p.parent.name == "social" and not p.stem[-1].isdigit():
                continue
            if group == "social" and "_" in p.stem:
                continue
            result[name] = "plume" if p.stem.startswith("palomo") else "cloth"
    return result
