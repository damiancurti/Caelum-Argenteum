"""Verify Palomo's two IQM exports, head attachment and unchanged chapter scale."""
from pathlib import Path
import json
import re
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/"assets/generators")]
from build_prologue_cast import SRC, MODEL, reduce_surface, encode, pack
from assets.validation_1182.verify import decoded_tracks


def check(mesh, iqm, label):
    points, ids, tracks = decoded_tracks(iqm, mesh)
    assert np.isfinite(tracks).all() and np.isfinite(points).all()
    names = list(mesh["joints"])
    palette = list(json.loads(str(mesh["palette"])))
    for finish, joint in (("Felt","head"), ("Ribbon","head"), ("Eye","head"), ("Silver","chest"),
                          ("Cravat","chest"), ("Saddle","pelvis"), ("Breeches","thigh.R")):
        keep = mesh["material"] == palette.index(finish)
        assert keep.any() and names.index(joint) in ids[keep], (label, finish)
        if joint == "head":
            assert (ids[keep] == names.index(joint)).all()
    head = tracks[:, names.index("head")]
    hat = points[mesh["material"] == palette.index("Felt")]
    plume = points[mesh["material"] == palette.index("Coat")]
    assert hat[:,2].min() < plume[:,2].max() < hat[:,2].max()
    crown = hat[np.argmax(hat[:,2])]
    eye = points[mesh["material"] == palette.index("Eye")].mean(axis=0)
    distance = np.linalg.norm(head[:,:,:3] @ (crown-eye),axis=1)
    assert np.ptp(distance) < .001
    print(label, len(tracks), "samples,", len(mesh["faces"]), "triangles")
    return tracks


def main():
    path = ROOT/"build/atelier1186/actors/107"
    with np.load(path.with_suffix(".npz")) as archive:
        mesh = dict(archive)
    studio = check(mesh, path.with_suffix(".iqm").read_bytes(), "Studio")
    scale = re.search(r"class CaelumScenePalomo .*?Scale ([0-9.]+);",
                      (SRC/"caelum/data/CaelumChapterFigures.zs").read_text("utf8"), re.S)
    palette = json.loads(str(mesh["palette"]))
    coat = mesh["material"] == list(palette).index("Coat")
    height = float(mesh["position"][coat,2].max())
    assert abs(height*float(scale.group(1))-66) < .001
    reduce_surface(mesh,66/height)
    final = (SRC/MODEL/"Palomo.iqm").read_bytes()
    assert final == encode(mesh)
    assert (SRC/"shaders/chapter/Palomo.fp").read_text("utf8") == pack.shader(palette)
    campaign = check(mesh, final, "Chapter")
    assert np.array_equal(campaign, studio)
    print("Identical skeletal tracks, fitted costume, chapter height and shader verified")


if __name__ == "__main__":
    main()
