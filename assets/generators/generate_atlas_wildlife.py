"""Build original animated low-poly Argentine wildlife and place small groups in native habitats."""
import argparse
import io
import json
import math
import random
import struct
from pathlib import Path
from PIL import Image, ImageDraw, PngImagePlugin
from shapely import constrained_delaunay_triangles, get_parts
from shapely.geometry import LineString, Point, box
from shapely.ops import polygonize, unary_union

from atlas_ecology import DATA, Habitat, inputs, vegetation, write_placements
from campaign_atlas import ROOT, destinations
from generate_nahuelito_model import Mesh, md3
from animal_eye_socket import carve
from wildlife_gait import letters, run_frames, run_states
from native_wildlife_sculpt import MOUTH_COLORS, move_attachment, pose_native_anatomy, sculpt

WILDLIFE = json.loads((ROOT / "assets/campaign/ATLAS_WILDLIFE.json").read_bytes())
PALETTES = {
    "Capybara": [(127,85,49),(165,117,73),(85,55,39),(37,29,25),(190,144,98),(64,46,33)],
    "Rhea": [(115,110,96),(160,151,128),(76,72,62),(32,31,28),(191,179,143),(104,91,63)],
    "Guanaco": [(163,106,58),(216,199,161),(103,81,66),(33,29,26),(187,150,100),(58,50,43)]
}


SPRITES={"Capybara":"ACPY","Rhea":"ARHE","Guanaco":"AGUA"}

# Jaw condyle (X,Z), fall of the lip towards the nose, cheek blend length,
# maximum gape in degrees. The last eight samples belong to the walk cycle.
JAWS = {
    "Capybara": ((20.5,20.6),-.085,2.5,22,(.06,.43,.87,1,.56,.12,0,0)),
    "Rhea": ((17.3,54.95),-.075,1.2,29,(0,0,.2,.65,1,.62,.16,0)),
    "Guanaco": ((19.2,55.9),-.095,2.1,24,(.12,.53,1,.70,.28,0,0,0)),
}


def split_mouth(mesh, kind):
    """Separate the real muzzle surface at the lips; close both halves inside."""
    (hx,hz),slope,_,_,_=JAWS[kind]
    seam=lambda x:hz+slope*(x-hx)
    edges=[]
    faces=[]
    cache={}

    def vertex(sample,part,material):
        key=(part,material,tuple(round(k,8) for k in sample))
        if key not in cache:
            cache[key]=mesh.vertex(sample[:3],sample[3:],part)
        return cache[key]

    def polygon(samples,part,material):
        ids=[vertex(s,part,material) for s in samples]
        for i in range(1,len(ids)-1):
            tri=(ids[0],ids[i],ids[i+1])
            if len(set(tri))==3:faces.append((str(material),tri))

    for material,tri in mesh.faces:
        if mesh.parts[tri[0]]!="muzzle":
            faces.append((material,tri))
            continue
        samples=[(*mesh.vertices[i],*mesh.uv[i]) for i in tri]
        upper=[];lower=[];crossings=[]
        a=samples[-1]
        for b in samples:
            da=a[2]-seam(a[0]);db=b[2]-seam(b[0])
            if (da<0<db) or (db<0<da):
                fraction=da/(da-db)
                meet=tuple(v+(w-v)*fraction for v,w in zip(a,b))
                upper.append(meet);lower.append(meet);crossings.append(meet[:2])
            if db>=0:upper.append(b)
            if db<=0:lower.append(b)
            if db==0:crossings.append(b[:2])
            a=b
        polygon(upper,"head",material)
        polygon(lower,"jaw",material)
        if len(crossings)==2:
            edge=[tuple(round(v,7) for v in p) for p in crossings]
            if edge[0]!=edge[1]:edges.append(LineString(edge))

    # The skull and muzzle overlap. Union their actual cross-sections so the
    # opening has one palate and one mouth floor, without internal face seams.
    section=unary_union(list(polygonize(unary_union(edges))))
    if section.is_empty:
        raise ValueError(f"{kind}: the lip cut has no enclosed section")
    _,bottom,right,top=section.bounds
    opening=section.intersection(box(hx,bottom,right,top))
    for patch in get_parts(constrained_delaunay_triangles(opening)):
        xy=list(patch.exterior.coords)[:3]
        if not patch.exterior.is_ccw:xy.reverse()
        samples=[(x,y,seam(x),.48,.53) for x,y in xy]
        polygon(samples,"jaw",6)
        polygon(samples[::-1],"head",6)
    mesh.faces=faces


def build_model(kind, sprite_dir=None, species=None, *, artisan=None):
    mesh = Mesh()
    joints = {}
    def oval(center, radii, color=0, part="body", rings=6, sides=12):
        mesh.ellipsoid(center,radii,part,str(color),rings,sides)
    def rod(points, color, part, sides=8):
        mesh.tube(points,part,sides,24,False,str(color))
    def leg(x, y, z, knee_x, knee_z, foot_x, foot_z, width, bird=False):
        key = "leg" + str(len(joints))
        joints[key] = ((x,y,z),(knee_x,y,knee_z),1 if (x>0)==(y>0) else -1)
        rod([(x,y,z,width,width),(knee_x,y,knee_z,width*.58,width*.58)],0,key)
        rod([(knee_x,y,knee_z,width*.62,width*.62),(foot_x,y,foot_z,width*.42,width*.47)],5,key+"L")
        if bird:
            for side in (-1,0,1):
                rod([(foot_x,y,1,1.1,.9),(foot_x+5-abs(side),y+side*2.6,.5,.42,.4)],5,key+"L",6)
        else:
            oval((foot_x+1,y,foot_z),(width,width*.68,foot_z),5,key+"L",4,8)
    if kind=="Capybara":
        oval((-2,0,15),(21,10.5,12))
        oval((11,0,19),(13,8.8,9))
        oval((20,0,23),(10.5,7.4,7.2),0,"muzzle")
        oval((26,0,21),(7.2,6.3,4.9),2,"muzzle")
        split_mouth(mesh,kind)
        oval((26.0,0,20.13),(4.75,2.85,.46),7,"jaw",5,12)
        for side in (-1,1):
            oval((31.25,side*.72,19.12),(.7,.56,1.27),8,"head",5,8)
            oval((30.56,side*.68,19.79),(.57,.54,.79),8,"jaw",5,8)
        for side in (-1,1):
            oval((16,side*5.6,29.1),(2.7,1.2,3.0),2,"head")
            carve(mesh,"head",side,(23.7,25.7),(1.38,.87),.32,0,3,2,3)
            oval((31.2,side*3.2,22.7),(1,.85,.62),3,"head",4,8)
            leg(11,side*5.9,14,9,7,11,1.45,3.1)
            leg(-14,side*6.4,14,-17,7,-14,1.6,3.6)
    if kind=="Rhea":
        oval((-3,0,29),(16.5,10,12.2))
        oval((-12,0,30),(13,8.5,7.3),2)
        for side in (-1,1):
            oval((-4,side*7,30),(13,3.8,7.4),1)
            for j in range(5):
                rod([(-3-j*1.5,side*(8+j*.2),32-j*.55,2.1,2.4),
                     (-15-j*1.7,side*(7.8+j*.23),28-j*.65,.6,.7)],j%2,"body")
            leg(0,side*4.9,24,-3,12,0,1,2.1,True)
        rod([(5,0,31,5,5),(9,0,39,3.5,4.4),(12,0,49,2.7,3.2),(15,0,56,2.7,3)],1,"head")
        oval((16,0,55.5),(4.6,3.2,3.7),1,"muzzle")
        rod([(18,0,55.2,2.2,1.7),(21.8,0,54.84,1.35,.90),(24.8,0,54.39,.18,.25)],5,"muzzle")
        split_mouth(mesh,kind)
        oval((20.25,0,54.73),(2.10,.73,.21),7,"jaw",4,10)
        for side in (-1,1):
            carve(mesh,"head",side,(17.7,56.4),(.93,.79),.23,1,3,5,3)
    if kind=="Guanaco":
        oval((-3,0,32),(19.2,8.7,11.5))
        oval((0,0,28),(13,7.9,6.8),1)
        rod([(-19,0,36,3,3),(-22,0,33,2.9,3),(-24,0,30,1.2,1.5)],1,"body")
        rod([(9,0,34,6.2,6.2),(13,0,43,4.9,5.4),(17,0,53,3.8,4.4),(18,0,58,3.1,3.8)],0,"head")
        oval((20,0,57.8),(6.9,4.1,4.7),2,"muzzle")
        oval((25,0,56.5),(4.5,3.3,2.65),1,"muzzle")
        split_mouth(mesh,kind)
        oval((24.43,0,55.40),(3.30,1.68,.34),7,"jaw",5,12)
        for side in (-1,1):
            oval((27.73,side*.56,55.23),(.50,.49,.33),8,"jaw",4,8)
        for side in (-1,1):
            rod([(17,side*2.4,60,1.35,1.6),(16.8,side*3.5,65.3,1.3,1.4),(17.1,side*4.1,69,.28,.3)],2,"head")
            carve(mesh,"head",side,(22,58.8),(1.22,.83),.29,2,3,5,3,elongated=True)
            oval((28,side*1.55,57.3),(.75,.58,.55),3,"head",4,8)
            leg(9,side*5.8,28,8,14,10,1.55,2.7)
            leg(-13,side*6,28,-17,14,-14,1.6,3.2)
    if species is not None:
        (artisan.sculpt if artisan else sculpt)(kind,mesh,joints)
    # The six original swatches and the oral tissues share one atlas. UVs remain inside
    # their swatch so texture filtering never mixes fur with eyes or hooves.
    palette=[*(species["palette"] if species else PALETTES[kind]),*MOUTH_COLORS]
    if kind=="Capybara":palette[8]=(186,134,72)
    tex=Image.new("RGB",(16*len(palette),32))
    rng=random.Random(943)
    # Draw legacy columns first to preserve the exact accepted fur noise.
    for bank in (range(96),range(96,tex.width)):
        for y in range(32):
            for x in bank:
                color=palette[x//16]
                grain=rng.randrange(-7,8)+int(4*math.cos(y*.45+(x%16)*.3))
                if species:
                    # A broad material ramp reveals carved forms in evenly lit atlas sectors.
                    color=[round(channel*(1.16-.57*y/31)) for channel in color]
                tex.putpixel((x,y),tuple(max(0,min(255,c+grain)) for c in color))
    png=io.BytesIO();tex.save(png,format="PNG")
    for material,tri in mesh.faces:
        for i in tri:
            if isinstance(mesh.uv[i],list):continue
            u,v=mesh.uv[i]
            mesh.uv[i]=[(int(material)*16+2+12*(u%1))/tex.width,(2+28*(v%1))/32]
    if species:
        import numpy as np
        xyz=np.asarray(mesh.vertices);triangles=np.asarray([t for _,t in mesh.faces])
        a,b,c=xyz[triangles].transpose(1,0,2)
        normals=np.cross(b-a,c-a)
        # Some caps and mirrored plates are double-sided. Use the position
        # from each torso for the side sign when estimating the baked key light.
        accum=np.zeros_like(xyz)
        for k in range(3):np.add.at(accum,triangles[:,k],normals)
        accum/=np.maximum(1.e-7,np.linalg.norm(accum,axis=1,keepdims=True))
        for i,(nx,ny,nz) in enumerate(accum):
            illumination=max(.04,min(.97,.47+.22*nx-.22*ny+.42*nz))
            mesh.uv[i]=(mesh.uv[i][0],(2+28*(1-illumination))/32)
    colored_faces=list(mesh.faces)
    mesh.faces=[("fur",tri) for _,tri in mesh.faces]
    def rotate(x,z,ox,oz,angle):
        c,s=math.cos(angle),math.sin(angle)
        return ox+(x-ox)*c-(z-oz)*s,oz+(x-ox)*s+(z-oz)*c
    posing=artisan.pose if artisan else pose_native_anatomy
    moving=artisan.move if artisan else move_attachment
    pivot = species["pivot"] if species else {"Capybara": (13,20), "Rhea": (6,36), "Guanaco": (12,39)}[kind]
    frames=[]
    for frame in range(12):
        walking=frame>=4;phase=2*math.pi*((frame-4)/8 if walking else frame/4)
        if kind in JAWS:
            (jaw_x,jaw_z),_,blend,max_gape,stride=JAWS[kind]
            gape=math.radians(max_gape)*(stride[frame-4] if walking else (0,.45,1,.3)[frame])
        points=[]
        for (x,y,z),part in zip(mesh.vertices,mesh.parts):
            if species and (part in ("head","jaw") or part.startswith("caiman_limb")):
                x,y,z=posing(kind,part,x,y,z,phase,walking)
            if kind in JAWS and part=="jaw":
                weight=max(0,min(1,(x-jaw_x)/blend))
                x,z=rotate(x,z,jaw_x,jaw_z,-gape*weight*weight*(3-2*weight))
            if walking and part.startswith("leg"):
                (hx,_,hz),(kx,_,kz),sign=joints[part.rstrip("L")]
                wave=math.sin(phase)*sign
                if part.endswith("L"):
                    bend=-max(0,math.cos(phase)*sign)*.23
                    if kind in ("Puma","Jaguar"):
                        # Ease in below the stifle or elbow so both joint rings stay welded.
                        bend*=max(0,min(1,(kz-z)/5))
                    x,z=rotate(x,z,kx,kz,bend)
                x,z=rotate(x,z,hx,hz,wave*(.29 if kind!="Capybara" else .36))
            elif part in ("head","jaw"):
                ox,oz=pivot
                x,z=rotate(x,z,ox,oz,math.sin(phase)*(.038 if walking else .065))
            if species:
                x,y,z=moving(kind,part,x,y,z,phase,walking)
            if not part.startswith(("leg","caiman_limb")):
                z+=.4*math.sin(phase*(2 if walking else 1))
            points.append((x,y,max(.1,z)))
        frames.append(points)
    frames.extend(run_frames(kind, mesh, joints, pivot, posing if species else None,
                             moving if species else None, rotate))
    if sprite_dir is not None:
        sprite_dir.mkdir(parents=True,exist_ok=True)
        for i,pose in enumerate(frames):
            # Give the extended tail room without changing earlier sprite anchors.
            if i in (0, 12):
                left=48
                if kind in ("Puma","Jaguar"):
                    left=max(left,2-math.floor(min(x*.95-y*.32 for frame in frames[i:i+12] for x,y,z in frame)))
            canvas=Image.new("RGBA",(left+48,88))
            draw=ImageDraw.Draw(canvas)
            def depth(face):
                return sum(pose[v][0]*.32+pose[v][1]*.95+pose[v][2]*.07 for v in face[1])
            for color,tri in sorted(colored_faces,key=depth):
                points=[pose[v] for v in tri]
                screen=[(round(left+x*.95-y*.32),round(78-z+(x*.32+y*.95)*.08)) for x,y,z in points]
                light=.82+.18*sum(q[2] for q in points)/(3*(species or WILDLIFE["species"][kind])["height"])
                draw.polygon(screen,fill=tuple(round(c*light) for c in palette[int(color)])+(255,))
            meta=PngImagePlugin.PngInfo();meta.add(b"grAb",struct.pack(">ii",left,78))
            canvas.save(sprite_dir/((species["sprite"] if species else SPRITES[kind])+chr(65+i)+"0.png"),pnginfo=meta)
    # The four existing rest samples keep their durations. A capybara smells the
    # ground, a rhea pecks and a guanaco looks around. Bind jaw and skull together.
    if species is None and kind in ("Capybara", "Rhea", "Guanaco"):
        ox, oz = pivot
        turns = {"Capybara": [(0,0),(-.22,.06),(-.35,-.08),(-.17,0)],
                 "Rhea": [(0,0),(-.18,.12),(-.42,.08),(-.09,0)],
                 "Guanaco": [(0,0),(.04,.25),(.07,.07),(-.1,-.19)]}
        for n, (dip, yaw) in enumerate(turns[kind]):
            for i, part in enumerate(mesh.parts):
                if part not in ("head", "jaw"):
                    continue
                x, y, z = frames[n][i]
                x, z = rotate(x, z, ox, oz, dip)
                x, y = rotate(x, y, ox, 0, yaw)
                frames[n][i] = (x, y, max(.1,z))
    name=kind.lower()
    binary,_,_=md3(mesh,frames,{"fur":f"models/caelum/fauna/{name}.png"})
    # The reusable exporter labels its original pilot. Name this model correctly.
    binary=binary[:8]+name.encode().ljust(64,b"\0")+binary[72:]
    return binary,png.getvalue()


def spots_for(habitat,row,plants,kind,info):
    n=row["numero"];rng=random.Random(94300+n)
    used=[Point(x/32,y/32) for _,x,y,_ in plants]
    result=[];centres=[]
    def clear(p):
        return habitat.free.contains(p) and all(p.distance(q)>=WILDLIFE["flock_spacing_metres"] for q in used)
    for _ in range(600):
        if len(centres)==WILDLIFE["groups_per_map"] or not habitat.routes:break
        p=habitat.sample(rng,WILDLIFE["road_offset_metres"])
        if not clear(p) or any(p.distance(q)<30 for q in centres):continue
        group=[p]
        for i in range(24):
            if len(group)==info["group"]:break
            a=rng.random()*math.tau;d=rng.uniform(5,10)
            q=Point(round(p.x+math.cos(a)*d),round(p.y+math.sin(a)*d))
            if clear(q) and all(q.distance(s)>=4 for s in group):group.append(q)
        if len(group)!=info["group"]:continue
        used.extend(group);centres.append(p)
        result.extend([f"CaelumWild{kind}",int(q.x*32),int(q.y*32),rng.randrange(360)] for q in group)
    if not result:raise ValueError(f"No free habitat on sheet {n}")
    return result


def main(models_only=False):
    models=ROOT/"src/models/caelum/fauna";models.mkdir(parents=True,exist_ok=True)
    for kind in WILDLIFE["species"]:
        model,skin=build_model(kind,ROOT/"src/sprites/caelum/fauna");name=kind.lower()
        (models/(name+".md3")).write_bytes(model);(models/(name+".png")).write_bytes(skin)
    if models_only:return
    bindings=[];actors=[];plans,catalogue=inputs();placements={}
    for kind,info in WILDLIFE["species"].items():
        name=kind.lower()
        bindings += [f"Model CaelumWild{kind}", "{", '    Path "models/caelum/fauna"',
                     f'    Model 0 "{name}.md3"',f'    Skin 0 "{name}.png"',"    CorrectPixelStretch","    DontCullBackFaces"]
        bindings += [f"    FrameIndex {SPRITES[kind]} {letter} 0 {i}" for i, letter in enumerate(letters(kind))]
        bindings += ["}",""]
        actors += [f"class CaelumWild{kind} : CaelumAtlasWildlife", "{",
                   f'    Default {{ Radius {info["radius"]}; Height {info["height"]}; Tag "$CA_WILD_{kind.upper()}"; }}',
                   f'    override double Stride() {{ return {info["step"]}; }}',
                   f'    override double RangeFromHome() {{ return {info["range"]}; }}',
                   "    States", "    {",f"    Spawn: {SPRITES[kind]} ABCD 8 {{ Observe(); }} Loop;",
                   f"    Walk: {SPRITES[kind]} EFGHIJKL 3 {{ Roam(); }} Loop;",
                   *run_states(kind, SPRITES[kind]),"    }","}",""]
        for row in destinations():
            if row["numero"] not in info["sheets"]:continue
            habitat=Habitat(plans[row["numero"]],row,catalogue)
            plants=vegetation(habitat,row) if row["region_id"] in DATA["palettes"] and row["numero"] not in DATA["excluded_sheets"] else []
            placements.setdefault(row["numero"],[]).extend(spots_for(habitat,row,plants,kind,info))
    for path,lines in (("atlas_wildlife.modeldef",bindings),("CaelumWildlifeSpecies.zs",actors)):
        (ROOT/"src/caelum/data"/path).write_bytes(("\n".join(lines)+"\n").encode())
    write_placements(ROOT/"src/caelum/data/CaelumWildlifePlacement.zs","CaelumWildlifePlacement",dict(sorted(placements.items())))
    print(sum(map(len,placements.values())),"animals across",len(placements),"maps")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models-only",action="store_true",help="Rebuild the three original models, skins and fallback sprites")
    main(parser.parse_args().models_only)
