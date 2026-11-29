"""Compare exported equine and bovine proportions on the same orthographic cameras."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'assets/generators'))
from character_mesh_frames import read_model

SOURCES = {"bull": ("bull/bull.md3", "bull/bull_skin.png"),
           "horse": ("vehicles/riding_horse.md3", "vehicles/riding_horse.png")}


def cut(meshes, axis, plane):
    sections = []
    for mesh in meshes:
        triangles = mesh.positions[0][mesh.faces]
        following = np.roll(triangles, -1, axis=1)
        intersect = (triangles[:,:,axis] < plane) != (following[:,:,axis] < plane)
        a, b = triangles[intersect], following[intersect]
        sections.append(a+(b-a)*((plane-a[:,axis])/(b[:,axis]-a[:,axis]))[:,None])
    return np.concatenate(sections)


def equine(meshes):
    result = {}
    for end, height in {"hoof": 1.15, "fetlock": 5.75, "cannon": 11.5,
                        "carpus_or_hock": 17.13, "forearm_or_gaskin": 23.75}.items():
        plane = cut(meshes, 2, height)
        dimensions = {}
        for name, front, side in (("left_fore", True, -1), ("right_fore", True, 1),
                                  ("left_hind", False, -1), ("right_hind", False, 1)):
            points = plane[((plane[:,0] > 4) if front else (plane[:,0] < -8)) & (plane[:,1]*side > .1)]
            dimensions[name] = [round(float(d),3) for d in np.ptp(points, axis=0)[:2]]
        result[end] = {"height": height, "fore_aft_depth_and_lateral_width": dimensions}
    return result


def bovine(meshes):
    def breadth(x, zlow, zhigh):
        row = cut(meshes, 0, x)
        region = row[(row[:,2] >= zlow) & (row[:,2] <= zhigh)]
        return round(float(np.ptp(region[:,1])),3)
    def belly(x):
        row = cut(meshes, 0, x)
        center = row[np.abs(row[:,1]+4.5)<5]
        return round(float(center[:,2].min()),3)
    return {"rib_cage_width_x5_z28_to43": breadth(5,28,43),
            "flank_width_xminus14_z24_to39": breadth(-14,24,39),
            "forehead_width_x36_z33_to41": breadth(36,33,41),
            "nose_width_x48_z24_to32": breadth(48,24,32),
            "brisket_lower_surface_center_x9": belly(9),
            "flank_lower_surface_center_xminus13": belly(-13)}


def records(meshes, selector):
    bank = set()
    for mesh in meshes:
        keep = selector(mesh.positions[0], mesh.uv)
        for j in np.flatnonzero(keep):
            # A duplicated MD3 vertex on a surface split still describes the same point.
            item = mesh.positions[:,j].tobytes() + mesh.uv[j].tobytes()
            bank.add(item)
    return bank


def same_fixed_parts(before, after):
    parts = {}
    selectors = {
        "head_and_articulated_jaw": lambda p,uv: (p[:,0]>24) & (p[:,2]>44),
        "tack_saddle_pad_reins_and_brass": lambda p,uv: np.isin(np.floor(uv[:,0]*9), [5,6,7]),
    }
    for name, test in selectors.items():
        a, b = records(before, test), records(after, test)
        assert len(a) and a == b, (name, len(a), len(b), len(a-b), len(b-a))
        parts[name] = len(a)
    return parts


def render(surfaces, skin, direction, center, scale, size):
    image = Image.new("RGB", size, (199,202,194))
    draw = ImageDraw.Draw(image)
    camera = np.array(direction, dtype=float)
    camera /= np.linalg.norm(camera)
    right = np.cross([0,0,1],camera)
    right /= np.linalg.norm(right)
    up = np.cross(camera,right)
    polygons = []
    light = np.array([.38,-.45,.81])
    for mesh in surfaces:
        positions = mesh.positions[0]
        local = positions-center
        xy = np.stack([size[0]/2+scale*(local@right), size[1]/2-scale*(local@up)],axis=1)[mesh.faces]
        tri = positions[mesh.faces]
        n = np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        n /= np.maximum(np.linalg.norm(n,axis=1)[:,None],.000001)
        uv = mesh.uv[mesh.faces].mean(1).clip(0,.9999)
        pixels = skin[(uv[:,1]*skin.shape[0]).astype(int),(uv[:,0]*skin.shape[1]).astype(int)]
        shade = (.84+.23*np.abs(n@light))[:,None]
        colors = np.clip(pixels*shade+3,0,255).astype(np.uint8)
        polygons.extend(zip(tri.mean(1)@camera,xy,colors))
    for _, xy, color in sorted(polygons,key=lambda p:p[0]):
        draw.polygon(list(map(tuple, xy)), fill=tuple(color))
    return image


def package_files(source, names):
    if source.is_dir():
        return [(source / file).read_bytes() for file in names]
    with ZipFile(source) as package:
        return [package.read(file) for file in names]


def verify_rebuild(blender, candidate):
    import generate_riding_horse as horse

    with TemporaryDirectory() as temporary:
        output = Path(temporary)
        horse.DEST = output / "horse"
        horse.main()
        subprocess.run([str(blender.resolve()), "-b", "--python-exit-code", "1", "--python",
                        str(ROOT/"assets/generators/export_bull_model.py"), "--", "--output", str(output/"bull")],
                       cwd=ROOT, check=True)
        rebuilt = {}
        for name, (model, _) in SOURCES.items():
            artifact = output/name/Path(model).name
            released, = package_files(candidate, ["models/caelum/"+model])
            assert artifact.read_bytes() == released, (name,"rebuild diverged")
            rebuilt[name] = sha256(released).hexdigest()
        states, = package_files(candidate, ["caelum/actors/CaelumBullModelFrames.zs"])
        assert (output/"bull"/"frames.zs").read_text(encoding="utf8").splitlines() == states.decode().splitlines()
        manifest = json.loads((output/"bull"/"manifest.json").read_bytes())
        apertures = {}
        for action in ("Idle","Rest"):
            distances = [s["lip_centers_apart_mu"] for s in manifest["jaw_samples"] if s["action"]==action]
            apertures[action] = [min(distances),max(distances)]
        return {"blender":manifest["blender"],"identical_regenerated_md3":rebuilt,
                "bull_regenerated_frame_table_matches":True,"bull_lip_center_distance_mu":apertures}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous", type=Path, help="5.18.47 standalone IPK3 or source tree")
    parser.add_argument("candidate", type=Path, help="Candidate IPK3 or source tree")
    parser.add_argument("out", type=Path)
    parser.add_argument("--blender", type=Path, help="Rebake both production meshes with Blender 4.5.3 and the horse generator")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    sheet = Image.new("RGB", (1080, 886), (33,40,40))
    labels = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 17)
    for col, label in enumerate(("Front", "Profile", "Three-quarter")):
        labels.text((360*col+10,3),label,font=font,fill="white")
    report = {"units": "MD3 model units. The horse MODELDEF scale 2.5 compensates the actor scale 0.4.",
              "baseline": args.previous.parent.name if args.previous.is_file() else "source tree"}
    for i, (name, files) in enumerate(SOURCES.items()):
        blobs = [package_files(src, ["models/caelum/"+f for f in files])
                 for src in (args.previous,args.candidate)]
        before, after = [read_model(obj[0]) for obj in blobs]
        assert blobs[0][1] == blobs[1][1]
        stats = bovine if name == "bull" else equine
        entry = {"before_sha256":sha256(blobs[0][0]).hexdigest(), "after_sha256":sha256(blobs[1][0]).hexdigest(),
                 "unchanged_skin_sha256":sha256(blobs[0][1]).hexdigest(),
                 "before":stats(before), "after":stats(after)}
        if name == "horse":
            entry["unchanged_all_four_frames_and_uvs_unique_points"] = same_fixed_parts(before,after)
            for section in ("hoof","fetlock","cannon","carpus_or_hock","forearm_or_gaskin"):
                old_widths=entry["before"][section]["fore_aft_depth_and_lateral_width"]
                new_widths=entry["after"][section]["fore_aft_depth_and_lateral_width"]
                for limb in old_widths:
                    assert new_widths[limb][1]>old_widths[limb][1],(section,limb)
        else:
            for old, new in zip(before,after,strict=True):
                assert np.array_equal(old.faces,new.faces) and np.array_equal(old.uv,new.uv)
                assert old.positions.shape==new.positions.shape
            entry["unchanged_topology_uvs_and_frame_count"] = True
            old, new = before[0].positions, after[0].positions
            delta_old, delta_new = old[10]-old[0], new[10]-new[0]
            jaw = (old[0,:,0]>43) & (old[0,:,2]<31) & (np.linalg.norm(delta_old,axis=1)>3)
            assert np.array_equal(delta_old[jaw],delta_new[jaw])
            entry["unchanged_jaw_vertex_displacements_A_to_K"] = int(jaw.sum())
            sole = old[0,:,2]<1
            hoof = old[0,:,2]<3
            assert np.array_equal(old[0,sole],new[0,sole]) and np.array_equal(old[0,hoof,:2],new[0,hoof,:2])
            entry["sole_points_within_one_unit_of_floor_identical"] = int(sole.sum())
            entry["max_vertical_difference_below_three_units"] = float(np.max(np.abs(old[0,hoof,2]-new[0,hoof,2])))
            assert entry["max_vertical_difference_below_three_units"] <= 1/64
            for key in entry["before"]:
                gain = entry["after"][key] - entry["before"][key]
                lower = key.startswith(("flank_width","nose_width","brisket_lower"))
                assert (-gain if lower else gain) > .03, (key, gain)
        report[name]=entry
        for j,(meshes,data) in enumerate(zip((before,after),blobs)):
            row=2*i+j
            label=("5.18.47","Candidate")[j]
            for k,cam in enumerate(((1,0,.045),(0,-1,.035),(.70,-.71,.09))):
                center = np.array([0., -2.6, 27.0]) if name=="bull" else np.array([0., 0., 33.0])
                # Keep the scale, lighting and cropping of each species identical between releases.
                scale = (3.07 if name=="bull" else 2.72)*1.5
                with Image.open(BytesIO(data[1])) as source:
                    frame=render(meshes,np.array(source.convert("RGB")),cam,center,scale,(540,285))
                sheet.paste(frame.resize((360,190),Image.Resampling.LANCZOS),(k*360,28+row*214))
            labels.text((8,219+row*214),f"{name.capitalize()}  /  {label}",font=font,fill="white")
    if args.blender:
        report["reproducibility"] = verify_rebuild(args.blender,args.candidate)
    sheet.save(args.out/"horse-bull-comparison.jpg",quality=92)
    (args.out/"horse-bull-measurements.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")


if __name__ == "__main__":
    main()
