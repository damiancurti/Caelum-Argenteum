"""Diagnostic-only troop mesh tiers for the fixed #1040 native replay.

Generate both derived levels from the shipped geometry and original skins.
Nothing in the overlay is installed into a game or written to src/.
"""

import re
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "assets/generators"))
from character_mesh_frames import read_model, encode, Surface


def reduced(s, divisions):
    """Use a single bind-pose weld across all poses, keeping UV islands apart."""
    cell = np.ptp(s.positions[0], axis=0).max() / divisions
    if cell <= 0:
        return s
    grid = np.rint(s.positions[0] / cell).astype(int)
    keys = np.c_[grid, np.floor(s.uv * 8).astype(int)]
    _, mapping = np.unique(keys, axis=0, return_inverse=True)
    mapping = mapping.ravel()
    n = np.bincount(mapping)
    faces = mapping[s.faces]
    faces = faces[np.all(np.diff(np.sort(faces, axis=1), axis=1) > 0, axis=1)]
    if not len(faces):
        return s
    _, keep = np.unique(np.sort(faces, axis=1), axis=0, return_index=True)
    used, indices = np.unique(faces[sorted(keep)], return_inverse=True)

    def average(x):
        out = np.zeros((len(n), x.shape[-1]))
        np.add.at(out, mapping, x)
        return (out / n[:, None])[used]

    return Surface(
        np.array([average(f) for f in s.positions]),
        indices.reshape(-1, 3),
        average(s.uv),
        s.shader,
    )


def write_tiers(overlay, game):
    names = {p.lower(): p for p in game.namelist()}
    bindings = []
    actors = ["class DetailSprite1042 : Actor {}"]
    generated = {}
    for source, actor in [
        ("port_troops", "CaelumPortDefender"),
        ("native_creatures", "CaelumMandinga"),
    ]:
        data = game.read(names["caelum/data/" + source + ".modeldef"]).decode()
        blocks = re.findall("Model " + actor + r"\s*\{[^}]*\}", data)
        if not blocks:
            raise ValueError(actor)
        for tier, divisions in [("Middle", 30), ("Low", 15)]:
            alias = actor + tier + "1042"
            actors.append("class " + alias + " : Actor {}")
            for block in blocks:
                path = re.search(r'Path "([^"]+)"', block)[1]
                model = re.search(r'Model 0 "([^"]+\.md3)"', block)[1]
                target = tier.lower() + "_" + model
                dest = path + "/" + target
                if dest not in generated:
                    surfaces = read_model(
                        game.read(names[(path + "/" + model).lower()])
                    )
                    lod = [reduced(s, divisions) for s in surfaces]
                    generated[dest] = (
                        sum(len(s.faces) for s in surfaces),
                        sum(len(s.faces) for s in lod),
                    )
                    overlay.writestr(dest, encode(target, lod))
                bindings.append(
                    block.replace(actor, alias).replace(
                        '"' + model + '"', '"' + target + '"'
                    )
                )
    for tier in ("middle", "low"):
        pairs = [v for p, v in generated.items() if "/" + tier + "_" in p]
        print(tier, len(pairs), np.sum(pairs, axis=0))
    overlay.writestr("MODELDEF", "\n".join(bindings) + "\n")
    return "\n".join(actors) + "\n"


def tier_script(data):
    marker = "    override void Tick()\n    {"
    if data.count(marker) != 1:
        raise ValueError("Tick anchor")
    return data.replace(
        marker,
        """
    transient int TrialTier;
    void UpdateTier()
    {
        let cam=players[0].camera;
        if(cam==null || health<=0 || MaintenancePopulation==null || !MaintenancePopulation.HighDensity)return;
        bool guard=self is 'CaelumPortDefender';
        if(!guard && !(self is 'CaelumMandinga'))return;
        double distance=Distance3D(cam);
        int tier=distance<=1024?1:distance<=2048?2:distance<=4096?3:4;
        if(tier==TrialTier)return;
        TrialTier=tier;
        if(tier==4)A_ChangeModel('DetailSprite1042');
        else if(tier==3)A_ChangeModel(guard?'CaelumPortDefenderLow1042':'CaelumMandingaLow1042');
        else if(tier==2)A_ChangeModel(guard?'CaelumPortDefenderMiddle1042':'CaelumMandingaMiddle1042');
        else A_ChangeModel(guard?'CaelumPortDefender':'CaelumMandinga');
    }
"""
        + marker
        + "\n        UpdateTier();",
    )
