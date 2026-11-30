"""Fit coloured eyes to the original facial planes, preserving each creature's rig and UV palette."""
import json
import math
from pathlib import Path

try:
    from .bestiary_eye_patch import carve
except ImportError:
    from bestiary_eye_patch import carve
from shapely import union_all
from shapely.geometry import Point,Polygon

DATA=Path(__file__).resolve().parents[1]/"source/art/bestiary_eyes_970/DESIGN.json"
DESIGN=json.loads(DATA.read_bytes())
SPECIES=DESIGN["species"]


def position(shape):
    point=shape["center"];t=shape.get("authored_transform")
    if t is None:return point,0,(1,1,1)
    yaw=math.radians(t["yaw"]);c,s=math.cos(yaw),math.sin(yaw)
    x,y,z=[(v-o)*f for v,o,f in zip(point,t["origin"],t["scale"])]
    tx,ty,tz=t["target"]
    return (tx+x*c-y*s,ty+x*s+y*c,tz+z),yaw,t["scale"]


def material_sample(design,name):
    m=design["materials"][name]
    if "sample" in m:return tuple(m["sample"])
    if "tile" in m:
        x,y=m["tile"]
        return ((x+.5)/design["atlas"]["columns"],(y+.5)/design["atlas"]["rows"])
    box=m["uv_rect"]
    return ((box[0]+box[2])*.5,(box[1]+box[3])*.5)


def shape_label(s):
    return s.get("name") or s["part"]


def fit(builder,design,audit=None):
    mode=SPECIES.get(design.get("catalogue_id"),SPECIES.get(design.get("species")))
    if not mode:
        return builder(design)
    shapes=design["shapes"]
    forward=mode=="forward"
    eyes=[s for s in shapes if s.get("material")=="eye"] if forward else [s for s in shapes if "eye" in shape_label(s)]
    if not eyes:return builder(design)
    def ocular(s):
        if s in eyes or any(word in shape_label(s) for word in ("iris","pupil")):return True
        if forward and s.get("kind") in ("ear","ellipsoid") and s["material"]=="dark":
            return any(math.dist(s["center"],e["center"])<1 for e in eyes)
        return False
    payload=builder(dict(design,shapes=[s for s in shapes if not ocular(s)]))
    mesh=payload[0] if isinstance(payload,tuple) else payload
    for eye in eyes:
        label=shape_label(eye)
        prefix=label.split("_",1)[0]+"_" if label.startswith("h") and label.split("_",1)[0][1:].isdigit() else ""
        cranial=prefix+"cranium"
        host=cranial if cranial in mesh.parts else "head"
        centre,yaw,scales=position(eye);side=1 if eye["center"][1]>0 else -1
        surface=DESIGN["surface_fit"].get(design.get("catalogue_id"),{})
        host=surface.get("right" if side>0 else "left",host)
        facial_forward=forward or surface.get("axis")=="forward"
        if forward:skin="fur"
        else:skin=next(s["material"] for s in shapes if s["part"]==host and s.get("kind") in ("ellipsoid","ellipsoid_patch","asymmetric","face"))
        centre=(centre[0]+surface.get("x_offset",0),centre[1],centre[2])
        nx,ny=(math.cos(yaw),math.sin(yaw)) if facial_forward else (-side*math.sin(yaw),side*math.cos(yaw))
        tx,ty=ny,-nx
        head=[p for p,part in zip(mesh.vertices,mesh.parts) if part==host]
        normal_mid=(min(x*nx+y*ny for x,y,z in head)+max(x*nx+y*ny for x,y,z in head))*.5
        original=mesh.vertices
        mesh.vertices=[(x*tx+y*ty,x*nx+y*ny-normal_mid,z) for x,y,z in original]
        x=centre[0]*tx+centre[1]*ty;z=centre[2]
        rx=eye["radii"][1 if facial_forward else 0]*scales[1 if facial_forward else 0]
        rz=eye["radii"][2]*scales[2]
        # Use the original mark wherever the cut fits into the face. A mark on a
        # floating sphere may need to move slightly inwards to reach the skull.
        face=[]
        for _,tri in mesh.faces:
            if mesh.parts[tri[0]]!=host:continue
            pts=[mesh.vertices[i] for i in tri]
            if max(v[1] for v in pts)<=0:continue
            poly=Polygon([(v[0],v[2]) for v in pts])
            if poly.area>1e-9:face.append(poly)
        hull=union_all(face,grid_size=1e-8) if surface.get("axis")=="forward" else union_all(face);safe=hull.buffer(-max(rx,rz)*1.06)
        if safe.is_empty:raise ValueError(f"Eye is too large for {label} on {host}, {hull.bounds}, rx={rx}, rz={rz}")
        mark=Point(x,z)
        if not safe.covers(mark):
            from shapely.ops import nearest_points
            mark=nearest_points(safe,mark)[0]
        start=len(mesh.vertices)
        fraction=.24 if forward else .27
        depth=min(rx,rz)*fraction*surface.get("depth_scale",1)
        carve(mesh,host,1,(mark.x,mark.y),(rx,rz*.84),depth,skin,"dark","eye" if forward else "iris","dark",snap=surface.get("axis")=="forward")
        for material,tri in mesh.faces:
            for i in tri:
                if i>=start and mesh.uv[i]==(.48,.53):mesh.uv[i]=material_sample(design,material)
        back=[(x*tx+(y+normal_mid)*nx,x*ty+(y+normal_mid)*ny,z) for x,y,z in mesh.vertices[start:]]
        mesh.vertices=original+back
        if isinstance(payload,tuple):payload[1].extend([eye["anchor"]]*len(back))
        if audit is not None:
            index=mesh.faces[-1][1][-1]
            audit.append(dict(label=label,part=host,point_index=index,normal=[nx,ny,0],
                              radii=[rx,rz*.84],depth=depth*1.04,centre_adjustment=mark.distance(Point(x,z))))
    return payload


def nahuelito(builder,design,audit=None):
    """Keep the river serpent's jaw, nostrils and brow; cut only its former eye layers."""
    mesh=builder(design);data=design["geometry"]["eyes"]
    x,offset,z=data["center"]
    for side in (-1,1):
        layers={"hide":(0,data["socket_radii"]),"iris":(.65,data["iris_radii"]),"dark":(1,data["pupil_radii"])}
        def old_eye(face):
            material,tri=face
            if material not in layers or mesh.parts[tri[0]]!="head":return False
            drift,radii=layers[material];centre=(x,side*(offset+drift),z)
            return all(abs(sum(((a-b)/r)**2 for a,b,r in zip(mesh.vertices[i],centre,radii))-1)<1e-6 for i in tri)
        mesh.faces=[f for f in mesh.faces if not old_eye(f)]
        start=len(mesh.vertices);rx,_,rz=data["iris_radii"]
        carve(mesh,"head",side,(x,z),(rx*1.3,rz),min(rx,rz)*.23,"hide","dark","iris","dark")
        if audit is not None:
            tri=mesh.faces[-1][1]
            index=min(tri,key=lambda i:abs(mesh.vertices[i][0]-x)+abs(mesh.vertices[i][2]-z))
            audit.append(dict(label=str(side),part="head",point_index=index,normal=[0,side,0],radii=[rx*1.3,rz]))
        for mat,tri in mesh.faces:
            if mat!="iris":continue
            for i in tri:
                if i>=start:
                    px,_,pz=mesh.vertices[i]
                    mesh.uv[i]=(.5+(px-x)/(2*rx),.5-(pz-z)/(2*rz))
    return mesh


def cuero(builder,design,surface,audit=None):
    """Sink the two dorsal eyes into the original hide and project the existing iris painting."""
    mesh=builder(design);g=design["geometry"];eyes=g["eyes"]
    mesh.faces=[f for f in mesh.faces if not mesh.parts[f[1][0]].startswith("eye")]
    dx,_,dz=eyes["direction"];length=math.hypot(dx,dz);dx/=length;dz/=length
    rx=eyes["radius"]*eyes["horizontal_scale"];rz=eyes["radius"]*eyes["vertical_scale"]
    for cx,cy in eyes["centers"]:
        # The local outward axis points forward and up, as in the original dorsal rig.
        cz=surface(g,cx,cy);origin=cx*dx+cz*dz-2*eyes["depth"]
        ox=-cy;oz=-dz*cx+dx*cz;original=mesh.vertices
        mesh.vertices=[(-y,x*dx+z*dz-origin,-x*dz+z*dx) for x,y,z in original]
        start=len(mesh.vertices)
        carve(mesh,"body",1,(ox,oz),(rx,rz),eyes["rim_radius"],"hide","hide","iris","iris")
        if audit is not None:
            audit.append(dict(label=str(cy),part="body",point_index=mesh.faces[-1][1][-1],normal=[dx,0,dz],radii=[rx,rz]))
        chart=mesh.vertices[start:]
        mesh.vertices=original+[(dx*(y+origin)-dz*z,-x,dz*(y+origin)+dx*z) for x,y,z in chart]
        atlas=design["atlas"];margin=atlas["inset"]
        for material,tri in mesh.faces:
            for i in tri:
                if i<start or mesh.uv[i]!=(.48,.53):continue
                if material=="iris":
                    x,_,z=chart[i-start]
                    u=.5-(x-ox)/(1.25*rx);v=.5-(z-oz)/(1.15*rz)
                else:
                    x,y,_=mesh.vertices[i];u=.5+x/(2*g["radii"][0]);v=.5-y/(2*g["radii"][1])
                col,row=atlas["tiles"][material]
                mesh.uv[i]=((col+margin+(1-2*margin)*u)/atlas["columns"],(row+margin+(1-2*margin)*v)/atlas["rows"])
    return mesh
