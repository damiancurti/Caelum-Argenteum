"""Build the two carried locksmith tools from closed geometry and owned game metals."""
import argparse
from io import BytesIO
import math
import struct

from PIL import Image, PngImagePlugin
from generate_inventory_consumable_models import prism
from generate_nahuelito_model import Mesh, md3
from render_native_sprites import SRC, render

FOLDER = "models/caelum/inventory/lock_tools"
FINISH = {
    "steel": "models/caelum/world/mate/silver_shade2.png",
    "polished": "models/caelum/world/mate/silver_shade7.png",
    "dark": "models/caelum/world/mate/silver_shade0.png",
}


def plate(mesh, outline, position, depth, label, material):
    prism(mesh, dict(outline=outline, depth=depth, center=position, part=label, material=material))


def padlock():
    mesh = Mesh()
    plate(mesh, [(-13,-7),(-10,-10),(10,-10),(13,-7),(13,8),(11,10),(-11,10),(-13,8)],
          (0,0,10), 11, "chamfered lock body", "steel")
    path = [(-8, 0, 16),(-8, 0, 25)]
    for step in range(1, 17):
        angle = math.pi - step * math.pi / 16
        path.append((8 * math.cos(angle), 0, 25 + 8 * math.sin(angle)))
    path.append((8, 0, 16))
    # Each circular cross-section follows the tangent of the upright shackle.
    rings = []
    for i, (x, y, z) in enumerate(path):
        before, after = path[max(0, i-1)], path[min(len(path)-1, i+1)]
        dx, dz = after[0]-before[0], after[2]-before[2]
        length = math.hypot(dx, dz)
        ring = []
        for j in range(11):
            angle = j * math.tau / 10
            a, b = 2.15 * math.cos(angle), 2.15 * math.sin(angle)
            ring.append(mesh.vertex((x + dz/length*a, y+b, z-dx/length*a), (j/10, i/(len(path)-1)), "shackle"))
        rings.append(ring)
    for lower, upper in zip(rings, rings[1:]):
        for j in range(10):
            mesh.quad((lower[j],lower[j+1],upper[j+1],upper[j]), "polished")
    for i, ring in ((0,rings[0]),(-1,rings[-1])):
        center = mesh.vertex(path[i], (.5,.5), "shackle")
        for j in range(10):
            tri = (center,ring[j+1],ring[j]) if i == 0 else (center,ring[j],ring[j+1])
            mesh.faces.append(("polished",tri))
    # A slightly proud escutcheon and dark keyway remain legible in the small row.
    for side in (-1,1):
        mesh.ellipsoid((0,side*5.6,10),(4.8,.65,5.6),"escutcheon","polished",rings=6,segments=12)
        mesh.ellipsoid((0,side*6.2,11.1),(1.45,.25,1.55),"keyway","dark",rings=5,segments=10)
        plate(mesh,[(-.5,1),(.5,1),(1,-1.8),(-1,-1.8)],(0,side*6.3,9.6),.25,"key slot","dark")
        for x in (-9,9):
            mesh.ellipsoid((x,side*5.6,9),(1.25,.45,1.25),"rivet","polished",rings=5,segments=10)
    return mesh


def picks():
    mesh = Mesh()
    # Two separate files share a small riveted pivot, with a hooked and a raked tip.
    for index, tilt in enumerate((-.29,.25)):
        def rotate(x, z):
            return (math.cos(tilt)*x-math.sin(tilt)*z, math.sin(tilt)*x+math.cos(tilt)*z)
        handle=[(-1.6,-8),(-1.1,-10),(1.1,-10),(1.6,-8),(1.4,6),(-1.4,6)]
        x,z=rotate(0,-1)
        plate(mesh,[rotate(x,z) for x,z in handle],(x,index*2,13+z),2.4,"riveted handle","dark")
        bend=[(0,3),(0,16),(.7,17.8),(2.8,19),(3,21)] if index==0 else [
            (0,3),(0,15),(1.5,16.1),(.3,17.0),(1.7,18.0),(0,19.1)]
        rows=[]
        for x,z in bend:
            rx,rz=rotate(x,z)
            rows.append((rx,index*2,13+rz,.70,.72))
        mesh.tube(rows,"working tip",8,4,material="polished")
    mesh.ellipsoid((0,-1,5),(1.35,.7,1.35),"pivot","polished",rings=5,segments=10)
    return mesh


def output(path, data, check):
    if check:
        if not path.exists() or path.read_bytes() != data:
            raise ValueError(f"Stale lock art: {path}")
    else:
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(data)


def generate(check=False):
    for name, factory in (("padlock",padlock),("picks",picks)):
        mesh = factory()
        data, _, _ = md3(mesh, [mesh.vertices], FINISH)
        output(SRC/FOLDER/(name+".md3"),data,check)
    silver = "models/caelum/world/mate/silver.png"
    variants = [("b",FOLDER+"/padlock.md3",{}),("c",FOLDER+"/picks.md3",{}),
                ("d","models/caelum/inventory/documents/key.md3",{0:silver})]
    for letter, model, skins in variants:
        parts = [(model,None,skins,0,(1,1,1))]
        image, _, _ = render(parts, 1.33 if letter != "d" else .62, .16 if letter != "d" else .90, 4096, 165)
        crop = image.crop(image.getbbox())
        crop.thumbnail((60,60),Image.Resampling.LANCZOS)
        canvas = Image.new("RGBA",(64,64))
        canvas.paste(crop,((64-crop.width)//2,62-crop.height))
        meta=PngImagePlugin.PngInfo()
        meta.add(b"grAb", struct.pack(">ii",32,62))
        data=BytesIO()
        canvas.save(data,format="PNG",pnginfo=meta)
        output(SRC/"sprites/caelum/lock_tools"/("CKEY"+letter.upper()+"0.png"),data.getvalue(),check)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    generate(parser.parse_args().check)
