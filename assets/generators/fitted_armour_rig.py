"""Fit sculpted armour to the same animated triangles as the selected player body."""
from functools import cached_property
from pathlib import Path
import math

import numpy as np
from scipy.spatial import ConvexHull, cKDTree

from character_mesh_frames import ROOT, Surface, read_model
from generate_player_families import FAMILIES
from sculpted_humanoid import figure

MODELS = ROOT/"src/models/caelum"


def basis(triangles):
    x=triangles[...,1,:]-triangles[...,0,:]
    y=triangles[...,2,:]-triangles[...,0,:]
    x=x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-8)
    z=np.cross(x,y)
    z/=np.maximum(np.linalg.norm(z,axis=-1,keepdims=True),1e-8)
    return np.stack([x,np.cross(z,x),z],axis=-2)


class Driver:
    def __init__(self, pieces):
        self.tracks=np.concatenate([p[0] for p in pieces],axis=1)
        faces=[]
        offset=0
        for tracks,local in pieces:
            faces.append(local+offset)
            offset+=tracks.shape[1]
        self.faces=np.concatenate(faces)
        tri=self.tracks[0,self.faces]
        normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        self.faces=self.faces[np.linalg.norm(normal,axis=1)>.001]
        self.tri=self.tracks[0,self.faces].astype(float)
        self.tree=cKDTree(self.tri.mean(axis=1))

    def fit(self,points):
        _, closest=self.tree.query(points,k=min(12,len(self.tri)))
        tri=self.tri[closest]
        e1=tri[:,:,1]-tri[:,:,0]
        e2=tri[:,:,2]-tri[:,:,0]
        diff=points[:,None]-tri[:,:,0]
        dot=lambda a,b:np.sum(a*b,axis=2)
        aa,ab,bb=dot(e1,e1),dot(e1,e2),dot(e2,e2)
        da,db=dot(diff,e1),dot(diff,e2)
        det=np.maximum(aa*bb-ab*ab,1e-15)
        u=(bb*da-ab*db)/det
        v=(aa*db-ab*da)/det
        weights=np.maximum(0,np.stack([1-u-v,u,v],axis=2))
        weights/=weights.sum(axis=2,keepdims=True)
        projection=(tri*weights[:,:,:,None]).sum(axis=2)
        best=np.argmin(np.linalg.norm(points[:,None]-projection,axis=2),axis=1)
        rows=np.arange(len(points))
        indices=closest[rows,best]
        coordinates=weights[rows,best]
        local=np.einsum('vij,vj->vi',basis(self.tri[indices]),points-projection[rows,best])
        moving=self.tracks[:,self.faces[indices]]
        offset=np.einsum('fvij,vi->fvj',basis(moving),local)
        return np.einsum('fvtc,vt->fvc',moving,coordinates)+offset

    @cached_property
    def drape_tracks(self):
        # Smooth sections carry loose cloth around a moving limb. Binding its
        # distant hem to one triangle per vertex would pinch it near the knee.
        rest=self.tracks[0].astype(float)
        zmin,zmax=np.percentile(rest[:,2],[1,99])
        levels=np.linspace(zmin,zmax,12)
        centers=[]
        rotations=[]
        for height in levels:
            weights=np.exp(-.5*((rest[:,2]-height)/max(4,(zmax-zmin)/8))**2)
            weights/=weights.sum()
            center=np.einsum("v,fvi->fi",weights,self.tracks)
            covariance=np.einsum("vi,v,fvj->fij",rest-center[0],weights,self.tracks-center[:,None])
            left,_,right=np.linalg.svd(covariance)
            reflections=np.linalg.det(left@right)<0
            left[reflections,:,-1]*=-1
            rotations.append(left@right)
            centers.append(center)
        return levels,np.asarray(centers),np.asarray(rotations)

    def drape(self,points):
        levels,centers,rotations=self.drape_tracks
        interval=np.clip(np.searchsorted(levels,points[:,2])-1,0,len(levels)-2)
        blend=np.clip((points[:,2]-levels[interval])/(levels[interval+1]-levels[interval]),0,1)
        following=[]
        for index in (interval,interval+1):
            offset=points-centers[index,0]
            motion=np.einsum("vi,vfij->fvj",offset,rotations[index])
            following.append(motion+centers[index].transpose(1,0,2))
        return following[0]+(following[1]-following[0])*blend[None,:,None]

    @cached_property
    def bounds(self):
        return self.tri.min((0,1)),self.tri.max((0,1))

    def ring(self,z,angles,clearance=0):
        # Cut actual rest triangles and intersect rays with their convex outline.
        # This captures bust, ribcage, knees and foot length separately in each body.
        z=np.clip(z,self.bounds[0][2]+.018,self.bounds[1][2]-.018)
        ends=np.roll(self.tri,-1,axis=1)
        crossing=(self.tri[:,:,2]<z)!=(ends[:,:,2]<z)
        a,b=self.tri[crossing],ends[crossing]
        cut=a+(b-a)*((z-a[:,2])/(b[:,2]-a[:,2]))[:,None]
        xy=cut[:,:2]
        outline=xy[ConvexHull(xy).vertices]
        mid=(outline.min(0)+outline.max(0))*.5
        q=outline-mid
        edge=np.roll(outline,-1,axis=0)-outline
        ray=np.stack([np.cos(angles),np.sin(angles)],axis=1)
        def cross(a,b):return a[...,0]*b[...,1]-a[...,1]*b[...,0]
        den=cross(ray[:,None],edge[None,:])
        den=np.where(np.abs(den)>.000001,den,.000001)
        distance=cross(q,edge)[None,:]/den
        progress=cross(q[None,:,:],ray[:,None,:])/den
        hit=np.min(np.where((distance>0)&(progress>=-1e-6)&(progress<=1+1e-6),distance,np.inf),axis=1)
        if not np.all(np.isfinite(hit)):
            raise ValueError(f"Cannot trace body section at {z}")
        return np.column_stack((mid+ray*(hit+clearance)[:,None],np.full(len(ray),z)))


class Body:
    def __init__(self,identity):
        self.identity=identity
        designs=figure(FAMILIES[identity//2],bool(identity%2))
        self.groups={}
        for slot in ("shirt","trousers","boots","hands","belt"):
            sources=[]
            for bank in ("players","actions"):
                parts=read_model((MODELS/bank/f"b{identity}_{slot}.md3").read_bytes())
                sources.append(np.concatenate([s.positions for s in parts],axis=1))
            tracks=np.concatenate(sources)
            start=0
            for piece in designs[slot].parts:
                end=start+len(piece.vertices)
                entry=tracks[:,start:end],piece.triangles
                self.groups.setdefault((slot,piece.joint),[]).append(entry)
                start=end
            assert start==tracks.shape[1],(identity,slot)
        self.drivers={}
        self.drivers["torso"]=Driver([self.groups["shirt","torso"][0]])
        for side in (-1,1):
            s=str(side)
            arm=self.groups["shirt","arm"+s]
            thigh=self.groups["trousers","thigh"+s]
            shin=self.groups["trousers","shin"+s]
            boot=self.groups["boots","shin"+s]
            foot=self.groups["boots","foot"+s]
            hand=self.groups["hands","hand"+s]
            for name,pieces in (("arm",arm),("hand",hand),("thigh",thigh),("leg",thigh+shin),
                                ("shin",shin+boot[:1]),("ankle",boot[:1]),
                                ("foot",foot),("palm",hand[:1])):
                self.drivers[name+s]=Driver(pieces)
        self.scale=self.groups["shirt","torso"][0][0][0,:,2].max()/142

    def section(self,group,z,angles,clearance):
        return self.drivers[group].ring(z*self.scale,angles,clearance*self.scale)

    def moved(self,points,driver):
        if not driver.startswith("skirt"):
            return self.drivers[driver].fit(points)
        leg=self.drivers["leg"+driver[5:]].drape(points)
        torso=self.drivers["torso"].drape(points)
        weight=np.clip((points[:,2]/self.scale-79)/14,0,1)
        weight=weight*weight*(3-2*weight)
        return leg+(torso-leg)*weight[None,:,None]
