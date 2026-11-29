"""Fit a mandibular body below the existing painted muzzle before the head rig is evaluated."""
import math

import bmesh
from mathutils import Vector


def components(mesh):
    edges = {v.index: set() for v in mesh.vertices}
    for e in mesh.edges:
        a,b = e.vertices
        edges[a].add(b)
        edges[b].add(a)
    while edges:
        seed = next(iter(edges))
        group = {seed}
        todo = [seed]
        while todo:
            for other in edges.pop(todo.pop()):
                if other not in group:
                    group.add(other)
                    todo.append(other)
        yield group


def attach(obj, design):
    mesh = obj.data
    mouth = design["face_refinement"]["mouth_center"]
    painted = []
    for group in components(mesh):
        verts = [mesh.vertices[i].co for i in group]
        low = [min(p[k] for p in verts) for k in range(3)]
        high = [max(p[k] for p in verts) for k in range(3)]
        if low[0] > mouth[0]-.04 and high[2] < mouth[2]+.008 and high[0] > mouth[0]:
            painted.append((low[2],group))
        # Trim only the underside of the forehead/cheek sculpture. The broad
        # nose, both sculpted nostrils and the original mouth line remain fixed.
        if low[0]<.15 and .48 < high[0] < .49 and .49 < high[2] < .52:
            for i in group:
                v=mesh.vertices[i]
                x,y,z=v.co
                if x > .31:
                    oral=.247+min(1,(x-.31)/.14)*.004
                    if z<oral:
                        v.co.z=z+(oral-z)*min(1,(x-.31)/.065)
    if len(painted)!=2:
        raise ValueError("Expected the two baked lower-lip and mouth-line islands")
    lip,shadow=[g for _,g in sorted(painted,key=lambda pair:pair[0])]
    def sample(group):
        poly=next(p for p in mesh.polygons if all(i in group for i in p.vertices))
        return [mesh.uv_layers.active.data[i].uv.copy() for i in poly.loop_indices[:3]]
    swatches=[sample(lip),sample(shadow)]
    bm=bmesh.new()
    bm.from_mesh(mesh)
    uv=bm.loops.layers.uv.active
    skin=bm.verts.layers.deform.verify()
    head=obj.vertex_groups["Head"].index
    def face(verts,tone):
        f=bm.faces.new(verts)
        f.smooth=True
        for j,loop in enumerate(f.loops):
            loop[uv].uv=swatches[tone][j%3]
    def loft(rows, mandibular):
        rings=[]
        for x,z,wide,thick in rows:
            ring=[]
            for j in range(20):
                theta=math.tau*j/20
                p=bm.verts.new((x,wide*math.cos(theta),z+thick*math.sin(theta)))
                p[skin][head]=1.0
                ring.append(p)
            if rings:
                back=rings[-1]
                for j in range(20):
                    k=(j+1)%20
                    inner=math.sin(math.tau*(j+.5)/20)>.45
                    face([back[j],back[k],ring[k],ring[j]],int(inner or not mandibular))
            rings.append(ring)
        face(list(reversed(rings[0])),int(not mandibular))
        face(rings[-1],int(not mandibular))
        return rings
    jaw=loft(design["jaw_motion"]["mandible_sections"],True)
    loft(design["jaw_motion"]["palate_sections"],False)
    bm.verts.index_update()
    hinge=[v.index for v in jaw[0]]
    moving=sorted(lip|{v.index for row in jaw for v in row})
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return moving,hinge,sorted(lip),sorted(shadow)


def articulate(mesh, rest, pivot, degrees):
    angle=math.radians(degrees)
    c,s=math.cos(angle),math.sin(angle)
    for i,p in rest.items():
        delta=p-pivot
        mesh.vertices[i].co=pivot+Vector((c*delta.x+s*delta.z,delta.y,-s*delta.x+c*delta.z))
    mesh.update()
