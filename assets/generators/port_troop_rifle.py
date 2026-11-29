"""Fit the trigger and forestock to both hands in native rifle, recoil and reload poses."""
from functools import lru_cache
import numpy as np

from character_mesh_frames import Surface
from generate_resident_models import Attachment
from sculpted_humanoid import figure

KEYS=(18,19,20,21,22,26,27,28)


def unit(vector):
    return vector/max(1.e-9,np.linalg.norm(vector))


def rotate(from_dir,to_dir):
    u=unit(from_dir);v=unit(to_dir);axis=np.cross(u,v);c=np.dot(u,v)
    a,b,d=axis
    k=np.array([[0,-d,b],[d,0,-a],[-b,a,0]])
    return np.eye(3)+k+k@k/max(1.e-8,1+c)


@lru_cache(maxsize=1)
def chest():
    return Attachment('b0_shirt').fit(np.array([[4.,0,130]]))[:,0]-[4,0,130]


def targets(frame):
    move=chest()[frame]
    recoil=3.8 if frame in (21,27) else 0
    load=frame in (22,28)
    grip=move+np.array((17.0-recoil,-15,117 if load else 125))
    support=grip+np.array((13 if load else 26,2 if load else 1,3 if load else 5))
    return grip,support


def retarget(points,side,frame,hand):
    neutral_s=np.array([0,20.5*side,133]);neutral_e=np.array([.5,26*side,107.5]);neutral_w=np.array([6,27*side,83])
    shoulder=neutral_s+chest()[frame]
    target=targets(frame)[0 if side<0 else 1]
    line=unit(target-shoulder);upper=np.linalg.norm(neutral_e-neutral_s);lower=np.linalg.norm(neutral_w-neutral_e)
    distance=min(np.linalg.norm(target-shoulder),upper+lower-.04)
    wrist=shoulder+distance*line
    longitudinal=(upper**2-lower**2+distance**2)/(2*distance)
    pole=np.array([-3.,side*13,-18]);normal=unit(pole-line*(pole@line))
    elbow=shoulder+line*longitudinal+normal*np.sqrt(max(0,upper**2-longitudinal**2))
    rotation1=rotate(neutral_e-neutral_s,elbow-shoulder)
    rotation2=rotate(neutral_w-neutral_e,wrist-elbow)
    upper_v=(points-neutral_s)@rotation1.T+shoulder
    lower_v=(points-neutral_e)@rotation2.T+elbow
    weight=np.ones((len(points),1)) if hand else np.clip((112-points[:,2])/10,0,1)[:,None]
    return upper_v*(1-weight)+lower_v*weight


def posed_body(s,slot,joints):
    positions=s.positions.copy();neutral=positions[0]
    for frame in KEYS:
        for side in (-1,1):
            ids=joints==side
            positions[frame,ids]=retarget(neutral[ids],side,frame,slot=='hands')
    return Surface(positions,s.faces,s.uv,s.shader)


@lru_cache(maxsize=1)
def sleeve_joints():
    pieces=figure('human',False)['shirt'].parts
    return np.concatenate([np.full(len(p.vertices),-1 if p.joint.endswith('-1') else 1 if p.joint.endswith('1') else 0) for p in pieces])


def posed_gun(s,bore):
    neutral=s.positions[0]
    positions=s.positions.copy()
    for frame in KEYS:
        direction=np.array([1,.025,-.20 if frame in (22,28) else .06 if frame in (21,27) else .005])
        rotation=rotate(bore,direction)
        positions[frame]=(neutral-[6,-29,83])@rotation.T+targets(frame)[0]
    return Surface(positions,s.faces,s.uv,s.shader)
