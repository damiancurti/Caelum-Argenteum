"""Cut a lateral almond into a triangulated animal head and recess the coloured eye inside it."""
import math
from pathlib import Path
import sys

try:
    from shapely import constrained_delaunay_triangles
except ModuleNotFoundError:
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"build/atlas-lib"))
    from shapely import constrained_delaunay_triangles
from shapely import get_parts
from shapely.geometry import Polygon


def cross(a,b):
    return a[0]*b[1]-a[1]*b[0]


def sub(a,b):
    return (a[0]-b[0],a[1]-b[1])


def carve(mesh,part,side,centre,size,depth,skin,shadow,iris,pupil,elongated=False):
    """Replace the local skull triangles. Every iris sample lies below the original surface."""
    cx,cz=centre;rx,rz=size
    count=16
    contour=[]
    for j in range(count):
        phi=math.tau*j/count
        v=math.sin(phi)
        contour.append((cx+rx*math.cos(phi),cz+rz*math.copysign(abs(v)**1.3,v)))
    segments=list(zip(contour,contour[1:]+contour[:1]))
    aperture=Polygon(contour)
    knots=[{0.0} for _ in segments]
    original=[];keep=[]
    for material,triangle in mesh.faces:
        points=[(*mesh.vertices[i],*mesh.uv[i]) for i in triangle]
        if (any(mesh.parts[i]!=part for i in triangle) or max(side*p[1] for p in points)<=0
            or max(p[0] for p in points)<cx-rx or min(p[0] for p in points)>cx+rx
            or max(p[2] for p in points)<cz-rz or min(p[2] for p in points)>cz+rz):
            keep.append((material,triangle))
            continue
        projection=[(p[0],p[2]) for p in points]
        tri=Polygon(projection)
        if tri.area<1e-9 or tri.intersection(aperture).area<1e-9:
            keep.append((material,triangle))
            continue
        original.append(points)
        # Constrain every original triangle edge. Extending clip planes beyond
        # the aperture introduces T-junctions that sparkle after MD3 quantisation.
        a,b,c=projection
        ab=sub(b,a);ac=sub(c,a);signed=cross(ab,ac)
        for fragment in get_parts(constrained_delaunay_triangles(tri.difference(aperture))):
            outline=list(fragment.exterior.coords)[:3]
            if cross(sub(outline[1],outline[0]),sub(outline[2],outline[0]))*signed<0:outline.reverse()
            indices=[]
            for xy in outline:
                off=sub(xy,a);u=cross(off,ac)/signed;v=cross(ab,off)/signed
                vector=[p0+(p1-p0)*u+(p2-p0)*v for p0,p1,p2 in zip(*points)]
                indices.append(mesh.vertex(vector[:3],vector[3:],part))
            keep.append((material,tuple(indices)))
        # Split the new border wherever an old triangle crossed it. Its edge
        # then follows the actual faceted cheek, including changes of pitch.
        for j,(a,b) in enumerate(segments):
            d=sub(b,a)
            for p,q in zip(points,points[1:]+points[:1]):
                xy=(p[0],p[2]);e=(q[0]-p[0],q[2]-p[2])
                divisor=cross(d,e)
                if abs(divisor)<1e-9:continue
                t=cross(sub(xy,a),e)/divisor;u=cross(sub(xy,a),d)/divisor
                if 0<t<1 and 0<=u<=1:knots[j].add(round(t,8))
    mesh.faces=keep
    def height(x,z):
        heights=[]
        for a,b,c in original:
            ab=(b[0]-a[0],b[2]-a[2]);ac=(c[0]-a[0],c[2]-a[2])
            denom=cross(ab,ac)
            if abs(denom)<1e-9:continue
            p=(x-a[0],z-a[2]);u=cross(p,ac)/denom;v=cross(ab,p)/denom
            if min(u,v,1-u-v)>=-1e-5:heights.append(side*(a[1]+u*(b[1]-a[1])+v*(c[1]-a[1])))
        if not heights:raise ValueError(f"Eye aperture extends beyond the {part} at {(x,z)}")
        return max(heights)
    samples=[(a[0]+t*(b[0]-a[0])-cx,a[1]+t*(b[1]-a[1])-cz)
             for j,(a,b) in enumerate(segments) for t in sorted(knots[j])]
    def ring(sx,sz,inset):
        return [(cx+x*sx,side*(height(cx+x*sx,cz+z*sz)-inset),cz+z*sz) for x,z in samples]
    profile=[(1,1,0),(.83,.81,depth*.12),(.71,.64,depth),(.62,.56,depth*1.04),
             (.34 if elongated else .27,.15 if elongated else .31,depth*1.04)]
    rings=[ring(*r) for r in profile]
    # New vertices at material boundaries retain swatch identity in the MD3 UV atlas.
    def add(points,material):
        ids=[mesh.vertex(p,(.48,.53),part) for p in points]
        if side>0:ids.reverse()
        mesh.faces.extend((str(material),(ids[0],ids[i],ids[i+1])) for i in range(1,len(ids)-1))
    for a,b,material in zip(rings,rings[1:],(skin,skin,shadow,iris)):
        for i in range(len(samples)):
            j=(i+1)%len(samples)
            add((a[i],a[j],b[j],b[i]),material)
    middle=(cx,side*(height(cx,cz)-depth*1.04),cz)
    for i in range(len(samples)):
        add((middle,rings[-1][i],rings[-1][(i+1)%len(samples)]),pupil)
