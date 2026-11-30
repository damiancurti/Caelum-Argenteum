"""Trace the pupil sightline against every authored triangle, including nearby heads and garments."""
import math
import numpy as np


def visible(mesh,entries):
    triangles=np.asarray([[mesh.vertices[i] for i in tri] for _,tri in mesh.faces],dtype=np.float64)
    vertices,ends,tops=triangles.swapaxes(0,1)
    e1=ends-vertices;e2=tops-vertices
    result=[]
    for eye in entries:
        point=np.asarray(mesh.vertices[eye["point_index"]])
        base=np.asarray(eye["normal"],dtype=float)
        across=np.array((-base[1],base[0],0.0))
        across/=np.linalg.norm(across)
        up=np.cross(base,across)
        from_face=point-vertices
        q=np.cross(from_face,e1)
        # Adjacent heads may screen the surface normal. A short viewing arc tests
        # the actual inter-head opening, including upper and lower sightlines.
        selected=None
        for degrees in (0,12,24,36,48,60,70):
            for step in (0,1,7,2,6,3,5,4):
                a=math.radians(degrees);b=math.tau*step/8
                ray=base*math.cos(a)+(across*math.cos(b)+up*math.sin(b))*math.sin(a)
                p=np.cross(ray,e2);det=np.einsum("ij,ij->i",e1,p)
                inv=np.divide(1.0,det,out=np.zeros_like(det),where=abs(det)>1e-9)
                u=np.einsum("ij,ij->i",from_face,p)*inv;v=np.dot(q,ray)*inv;t=np.einsum("ij,ij->i",e2,q)*inv
                blocked=(abs(det)>1e-9)&(u>=-1e-8)&(v>=-1e-8)&(u+v<=1+1e-8)&(t>1e-5)
                if not blocked.any():
                    selected=(ray.tolist(),degrees);break
            if selected:break
        if not selected:
            raise ValueError(f"No exterior sightline to {eye['label']}")
        result.append(selected)
    return result
