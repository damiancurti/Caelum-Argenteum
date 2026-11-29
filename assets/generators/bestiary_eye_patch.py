"""Cut a recessed almond into one connected patch of an authored triangular face."""
import math

try:
    from shapely import constrained_delaunay_triangles, get_parts, union_all
except ModuleNotFoundError:
    from pathlib import Path
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"build/atlas-lib"))
    from shapely import constrained_delaunay_triangles, get_parts, union_all
from shapely.geometry import Polygon


def carve(mesh, part, side, centre, size, depth, skin, shadow, iris, pupil, snap=False):
    cx, cz = centre
    rx, rz = size
    rim = []
    for index in range(12):
        angle = math.tau * index / 12
        s = math.sin(angle)
        rim.append((cx + rx * math.cos(angle), cz + rz * math.copysign(abs(s) ** 1.3, s)))
    opening = Polygon(rim)
    near = opening.buffer(min(rx, rz) * .19)
    selected = []
    remainder = []
    samples = {}
    for material, indices in mesh.faces:
        points = [mesh.vertices[i] for i in indices]
        contour = [(round(p[0],9), round(p[2],9)) if snap else (p[0],p[2]) for p in points]
        (x1,z1),(x2,z2),(x3,z3)=contour
        signed = (x2-x1)*(z3-z1)-(z2-z1)*(x3-x1)
        if (mesh.parts[indices[0]] != part or signed*side >= -1e-9 or
                max(side*p[1] for p in points) <= 0 or
                max(x1,x2,x3) < near.bounds[0] or min(x1,x2,x3) > near.bounds[2] or
                max(z1,z2,z3) < near.bounds[1] or min(z1,z2,z3) > near.bounds[3]):
            remainder.append((material,indices))
            continue
        projected = Polygon(contour)
        if not near.intersects(projected):
            remainder.append((material,indices))
            continue
        selected.append((projected,points,indices,signed))
        for xy,index in zip(contour,indices):
            samples[xy]=index
    patch = union_all([row[0] for row in selected])
    if not patch.covers(opening):
        raise ValueError(f"Patch does not surround the eye on {part}: {opening.difference(patch).area}")
    mesh.faces = remainder
    def sample(x,z):
        # Each point has a witness on the original cheek for height and palette UV.
        for poly, points, indices, signed in selected:
            a,b,c=points
            u=((x-a[0])*(c[2]-a[2])-(z-a[2])*(c[0]-a[0]))/signed
            v=((b[0]-a[0])*(z-a[2])-(b[2]-a[2])*(x-a[0]))/signed
            if min(u,v,1-u-v)<-1e-6:continue
            uv=[mesh.uv[i] for i in indices]
            return (a[1]+u*(b[1]-a[1])+v*(c[1]-a[1]),
                    tuple(t0+u*(t1-t0)+v*(t2-t0) for t0,t1,t2 in zip(*uv)))
        raise ValueError(f"No facial triangle under {part} eye at {(x,z)}")
    def boundary(xz):
        if xz in samples:return samples[xz]
        x,z=xz;y,uv=sample(x,z)
        index=mesh.vertex((x,y,z),uv,part);samples[xz]=index
        return index
    for t in get_parts(constrained_delaunay_triangles(patch.difference(opening))):
        xy=list(t.exterior.coords)[:3]
        indices=[boundary(v) for v in xy]
        a,b,c=xy
        if ((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))*side>0:
            indices.reverse()
        mesh.faces.append((skin,tuple(indices)))
    def ring(sx,sz,inset):
        xyz=[]
        for x,z in rim:
            x=cx+(x-cx)*sx;z=cz+(z-cz)*sz
            y,_=sample(x,z)
            xyz.append((x,y-side*inset,z))
        return xyz
    rings=[ring(*v) for v in [(1,1,0),(.80,.75,depth*.25),(.64,.59,depth),(.32,.32,depth*1.04)]]
    def add(points,material):
        ids=[mesh.vertex(point,(.48,.53),part) for point in points]
        if side>0:ids.reverse()
        for j in range(1,len(ids)-1):mesh.faces.append((material,(ids[0],ids[j],ids[j+1])))
    for outer,inner,material in zip(rings,rings[1:],(skin,shadow,iris)):
        for i in range(len(rim)):
            j=(i+1)%len(rim)
            add((outer[i],outer[j],inner[j],inner[i]),material)
    middle=(cx,sample(cx,cz)[0]-side*depth*1.04,cz)
    for i in range(len(rim)):
        add((middle,rings[-1][i],rings[-1][(i+1)%len(rim)]),pupil)
