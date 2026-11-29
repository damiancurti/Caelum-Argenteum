"""Ray-check every fitted eye against its own bare skull, and locate it in the exported rest pose."""
import argparse
import importlib
import json
import math
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/"assets/generators"),str(ROOT/"build/atlas-lib")]
import bestiary_eye_sockets as eyes
from sightlines import visible
from generate_beast_men_models import prepared_design
from rebuild import MODULES


def lateral(mesh,part,side,centre):
    x,z=centre;depths=[]
    for _,tri in mesh.faces:
        if mesh.parts[tri[0]]!=part:continue
        a,b,c=[mesh.vertices[i] for i in tri]
        d=(b[0]-a[0])*(c[2]-a[2])-(b[2]-a[2])*(c[0]-a[0])
        if abs(d)<1e-9:continue
        u=((x-a[0])*(c[2]-a[2])-(z-a[2])*(c[0]-a[0]))/d
        v=((b[0]-a[0])*(z-a[2])-(b[2]-a[2])*(x-a[0]))/d
        if min(u,v,1-u-v)>=-1e-6:depths.append(side*(a[1]+u*(b[1]-a[1])+v*(c[1]-a[1])))
    if not depths:raise ValueError(f"Missing facial plane in {part}")
    return max(depths)


def audit():
    report={}
    expected=[]
    carve=eyes.carve
    def checked(mesh,part,side,centre,size,depth,*args,**kwargs):
        before=lateral(mesh,part,side,centre)
        carve(mesh,part,side,centre,size,depth,*args,**kwargs)
        after=lateral(mesh,part,side,centre)
        delta=before-after
        if abs(delta-depth*1.04)>.003:raise ValueError(f"{part}: expected recess {depth*1.04}, got {delta}")
        expected.append(round(delta,5))
    eyes.carve=checked
    try:
        for family in (*MODULES,"cuero_combat_model","nahuelito_combat_model"):
            module=importlib.import_module("generate_"+family)
            cfg=json.loads((module.SOURCE/"ANIMATION.json").read_bytes())
            if family in ("cuero_combat_model","nahuelito_combat_model"):
                animal=family.split("_")[0]
                rows=[(animal,{"design":cfg["source_design"]})]
            else:rows=cfg["species"].items()
            for name,row in rows:
                d=json.loads((ROOT/row["design"]).read_bytes())
                if name not in ("cuero","nahuelito") and d.get("catalogue_id") not in eyes.SPECIES:continue
                expected.clear();entries=[]
                if name=="cuero":mesh=eyes.cuero(module.original_geometry,d,module.surface,entries)
                elif name=="nahuelito":mesh=eyes.nahuelito(module.original_geometry,d,entries)
                else:mesh=eyes.fit(module.geometry,prepared_design(d),entries)
                if isinstance(mesh,tuple):mesh=mesh[0]
                obj=module.SOURCE/"editable"/(name+".obj")
                if not obj.is_file():obj=module.SOURCE/(name+".obj")
                vertices=[]
                for line in obj.read_text(encoding="utf8").splitlines():
                    if line.startswith("v "):
                        x,z,y=map(float,line.split()[1:]);vertices.append((x,-y,z))
                if len(expected)!=len(entries) or len(entries)!=(14 if name=="teju_jagua" else 2):
                    raise ValueError(f"{name}: {len(entries)} eyes")
                for eye in entries:
                    pupil_material="iris" if name=="cuero" else "dark"
                    iris_material="eye" if d.get("catalogue_id") in eyes.SPECIES and eyes.SPECIES[d["catalogue_id"]]=="forward" else "iris"
                    center=mesh.vertices[eye["point_index"]]
                    nearby={material for material,tri in mesh.faces
                            if mesh.parts[tri[0]]==eye["part"] and
                            max(math.dist(mesh.vertices[i],center) for i in tri)<max(eye["radii"])*1.2}
                    if pupil_material not in nearby or iris_material not in nearby:
                        raise ValueError(f"Missing original iris/pupil materials on {name} {eye['label']}")
                    if name=="cuero":
                        uv={mesh.uv[i] for mat,tri in mesh.faces if mat=="iris" for i in tri
                            if math.dist(mesh.vertices[i],center)<max(eye["radii"])}
                        if len(uv)<12:raise ValueError("Cuero eyes lost the original projected iris painting")
                    eye["iris_material"]=iris_material
                sightlines=visible(mesh,entries)
                index=min(range(len(entries)),key=lambda i:(sightlines[i][1],entries[i]["normal"][1]))
                e=entries[index]
                anchor=vertices[e["point_index"]]
                zspan=max(p[2] for p in vertices)-min(p[2] for p in vertices)
                raw_zspan=max(p[2] for p in mesh.vertices)-min(p[2] for p in mesh.vertices)
                report[name]={"depths_source_units":list(expected),"eyes":len(entries),"model":module.MODEL_PATH+"/"+name+".md3",
                              "camera_anchor":list(anchor),"normal":sightlines[index][0],"eye_radius_md3":round(e["radii"][0]*zspan/raw_zspan,5),
                              "sightlines":[{"label":q["label"],"host":q["part"],"clearance_angle":check[1],"iris_material":q["iris_material"],
                                             "direction":check[0],"native_pupil":list(vertices[q["point_index"]])} for q,check in zip(entries,sightlines)]}
    finally:eyes.carve=carve
    if sum(r["eyes"] for r in report.values())!=52 or len(report)!=20:raise ValueError("Incomplete bestiary coverage")
    return report


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("out",type=Path);args=ap.parse_args()
    args.out.write_text(json.dumps(audit(),indent=2,sort_keys=True)+"\n")
