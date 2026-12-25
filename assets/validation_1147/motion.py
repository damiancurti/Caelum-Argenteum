"""Build a deterministic social pose bank using the project's IQM skin and seat."""
from functools import lru_cache
from pathlib import Path
import struct
import sys
from types import SimpleNamespace

import numpy as np
from scipy.spatial.transform import Rotation

import poses as sheet

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "src/models/caelum"
sys.path.insert(0, str(ROOT / "assets/generators"))
from player_iqm import encode_iqm


@lru_cache(None)
def read_rig(stem, sample_index=sheet.SIT_FRAME):
    """Read only the flat IQM2 subset written by player_iqm."""
    raw = (MODELS / "rig" / (stem + ".iqm")).read_bytes()
    header = struct.unpack_from("<27I", raw, 16)
    assert raw.startswith(b"INTERQUAKEMODEL") and header[0] == 2
    arrays = {}
    for i in range(header[7]):
        code, _, fmt, n, offset = struct.unpack_from("<5I", raw, header[9] + 20*i)
        assert fmt in (7, 1)
        arrays[code] = np.frombuffer(raw, "<f4" if fmt == 7 else "u1", header[8]*n, offset).reshape(-1,n)
    faces = np.frombuffer(raw, "<u4", 3*header[10], header[11]).reshape(-1,3)
    mesh = SimpleNamespace(positions=[arrays[0]], uv=arrays[1], faces=faces)
    names = []
    for i in range(header[13]):
        off, parent = struct.unpack_from("<Ii", raw, header[14] + 48*i)
        assert parent == -1
        names.append(raw[header[4]+off:].split(b"\0",1)[0].decode())
    if header[19]:
        assert header[20] == len(names)*7
        poses = np.array([struct.unpack_from("<iI20f", raw, header[16]+88*i) for i in range(len(names))])
        assert (poses[:,1] == 127).all()
        frame = np.frombuffer(raw, "<u2", header[20], header[21] + 2*sample_index*header[20])
        channels = poses[:,2:9] + frame.reshape(-1,7)*poses[:,12:19]
        arrays["seat"] = Rotation.from_quat(channels[:,3:]).as_matrix(), channels[:,:3]
    return mesh, arrays, names


REFERENCE, SOURCE, JOINTS = read_rig("motion")
# The room has no weapons. Reserve unused grip transforms for props, retaining
# identical joint order/count for every native player attachment.
BONE = {name:i for i,name in enumerate(JOINTS)}
CURL, *CARDS = [BONE[key] for key in ("singlehandR","widearmR","wideforeR","widehandR")]
LONG_ARM = [BONE[x] for x in ("closearmR","closeforeR","closehandR")]
THUMB = BONE["singlearmR"]
INDEX, LONG_INDEX = BONE["singleforeR"],BONE["bowhandR"]
LONG_CURL, LONG_THUMB = BONE["bowarmR"],BONE["bowforeR"]
TIPS = {CURL:BONE["widearmL"], INDEX:BONE["wideforeL"],
        LONG_CURL:BONE["closearmL"], LONG_INDEX:BONE["closeforeL"]}
LEFT_CURL, LEFT_THUMB, LEFT_TIP = [BONE[k] for k in ("bowarmL","bowforeL","bowhandL")]
LEGS = [BONE[limb+side] for side in "LR" for limb in ("thigh","shin","foot")]
EYE = np.eye(3)


def unit(v):
    return v / np.linalg.norm(v)


def euler(x=0, y=0, z=0):
    return Rotation.from_euler("xyz", [x,y,z], degrees=True).as_matrix()


def swing(a,b):
    a, b = unit(a), unit(b)
    return Rotation.from_quat([*np.cross(a,b), 1 + a@b]).as_matrix()


def blend(a,b,t):
    # Shortest-arc rotation interpolation preserves limb lengths between cues.
    return Rotation.from_rotvec(Rotation.from_matrix(b@a.T).as_rotvec()*t).as_matrix()@a


def pivots(sign):
    return np.array([sheet.SHOULDER,sheet.ELBOW,sheet.PALM]) * [1,sign,1]


@lru_cache(None)
def reach(sign,hand,lift,long=False):
    if not hand:
        return EYE,EYE,EYE
    shoulder, elbow, palm = pivots(sign)
    goal, pole, facing = np.array(sheet.HANDS[hand],float)*[1,sign,1]
    if long and hand in sheet.MUZZLE:
        goal = np.array(sheet.MUZZLE[hand])*[1,sign,1]
    direction = goal - shoulder - [0,0,lift]
    axis = unit(direction)
    u = np.linalg.norm(elbow-shoulder)
    v = np.linalg.norm(palm-elbow)
    d = np.clip(np.linalg.norm(direction), abs(u-v)+.01, u+v-.01)
    along = (d*d+u*u-v*v)/(2*d)
    bend = unit(pole-axis*(pole@axis))
    upper = along*axis + np.sqrt(u*u-along*along)*bend
    lower = axis*d - upper
    arm = swing(elbow-shoulder,upper)
    fore = swing(palm-elbow,lower)
    # Rotate the palm around the forearm axis, distributing some twist to the cuff.
    normal = fore @ [0,-sign,0]
    roll = unit(lower)
    a,b = [n-roll*(n@roll) for n in (normal,facing)]
    angle = np.arctan2(roll@np.cross(a,b),a@b)
    def twist(fraction):
        return Rotation.from_rotvec(roll*angle*fraction).as_matrix()@fore
    wrist = twist(1)
    if hand in sheet.FINGERS:
        z = -unit(np.array(sheet.FINGERS[hand],float)*[1,-sign,1])
        y = -sign*unit(facing-z*(facing@z))
        wrist = np.column_stack((np.cross(y,z),y,z))
    return arm,twist(.36),wrist


def key(name,seated):
    right,left,*extra = sheet.POSES[name]
    head,pitch,lift,grip,index,other = extra + [(),0,0,0,0,0][len(extra):]
    angles = np.array([*(head or (0,0,0)),pitch,lift,grip,index,other],float)
    arms = [reach(s,h or ("lap" if seated else ""),lift) for s,h in ((-1,right),(1,left))]
    arms.append(reach(-1,right or ("lap" if seated else ""),lift,True))
    return angles,arms


def sample(keys,t,seated):
    if len(keys)==1:
        return key(keys[0][1],seated)
    for (start,a),(end,b) in zip(keys,keys[1:]):
        if t<=end:
            k = (t-start)/(end-start)
            k = k*k*(3-2*k)
            va,aa = key(a,seated)
            vb,ab = key(b,seated)
            return va+(vb-va)*k, [[blend(x,y,k) for x,y in zip(u,v)] for u,v in zip(aa,ab)]
    raise ValueError(t)


def pose(keys,t,seated):
    values,arms = sample(keys,t,seated)
    roll,nod,turn,pitch,lift,fist,index,other = values
    rot = np.tile(EYE,(len(JOINTS),1,1))
    pos = np.zeros((len(JOINTS),3))
    if seated:
        sr,sv = SOURCE["seat"]
        pos[:] = sv[BONE["pelvis"]]
        rot[LEGS],pos[LEGS] = sr[LEGS],sv[LEGS]
    hip,throat = np.array(sheet.HIP),np.array(sheet.THROAT)
    torso = euler(y=pitch)
    origin = pos[BONE["pelvis"]] + hip - torso@hip
    for joint in ("neck","chest","spine"):
        n = BONE[joint]
        rot[n] = torso if joint!="spine" else euler(y=pitch*.55)
        pos[n] += hip - rot[n]@hip
    for sign,side,(upper,fore,hand) in zip((-1,1,-1),"RLX",arms):
        s,e,c = pivots(sign)
        socket = s + [0,0,lift]
        elbow = socket + upper@(e-s)
        wrist = np.array(sheet.WRIST)*[1,sign,1]
        palm = elbow + fore@(wrist-e) + hand@(c-wrist)
        indices = LONG_ARM if side=="X" else [BONE[k+side] for k in ("arm","fore","hand")]
        for n,(r,p,q) in zip(indices,((upper,socket,s),(fore,elbow,e),(hand,palm,c))):
            rot[n] = torso@r
            pos[n] = origin + torso@(p-r@q)
        if side!="L":
            curl,thumb = (CURL,THUMB) if side=="R" else (LONG_CURL,LONG_THUMB)
            pointer = INDEX if side=="R" else LONG_INDEX
            knuckle = sheet.FINGER if side=="R" else sheet.LONG_FINGER
            for n,anchor,bend in ((curl,knuckle,euler(x=sheet.KNUCKLE_BEND*fist)),
                                  (pointer,knuckle,euler(x=sheet.KNUCKLE_BEND*fist*(1-index))),
                                  (thumb,sheet.THUMB,euler(x=42*fist,y=67*fist))):
                pivot = np.array(anchor)
                rot[n] = torso@hand@bend
                pos[n] = origin + torso@(palm+hand@(pivot-c)) - rot[n]@pivot
            pos[pointer] += torso@hand@[0,0,-index*sheet.INDEX_EXTENSION]
            # Fold the fingertips back to the palm around the moving knuckle.
            hinge = np.array(knuckle)-[0,0,sheet.TIP_DISTANCE]
            for joint,amount in ((curl,fist),(pointer,fist*(1-index))):
                tip = TIPS[joint]
                rot[tip] = rot[joint]@euler(x=sheet.TIP_BEND*amount)
                pos[tip] = pos[joint]+(rot[joint]-rot[tip])@hinge
        if side=="L":
            # The left grip is independent. Cards and earlier one-hand cues keep an open palm.
            mirror = np.array([1,-1,1])
            pivot = np.array(sheet.FINGER)*mirror
            for n,anchor,bend in ((LEFT_CURL,pivot,euler(x=-sheet.KNUCKLE_BEND*other)),
                                  (LEFT_THUMB,np.array(sheet.THUMB)*mirror,euler(x=-42*other,y=67*other))):
                rot[n] = torso@hand@bend
                pos[n] = origin + torso@(palm+hand@(anchor-c)) - rot[n]@anchor
            hinge = pivot-[0,0,sheet.TIP_DISTANCE]
            rot[LEFT_TIP] = rot[LEFT_CURL]@euler(x=-sheet.TIP_BEND*other)
            pos[LEFT_TIP] = pos[LEFT_CURL]+(rot[LEFT_CURL]-rot[LEFT_TIP])@hinge
        if side=="X":
            continue
        # Two cards are fanned in the left hand. The third travels with the right.
        for i in ([2] if side=="R" else [0,1]):
            n = CARDS[i]
            rot[n] = torso@euler((-16,13,-9)[i],-12,0)
            pos[n] = origin + torso@(palm+[(1,2,2)[i],(-5,0,3)[i],6])
    return rot,pos,origin+torso@throat,torso@euler(roll,nod,turn)


def build_bank():
    rotations,translations,rows = [],[],[]
    for seated in (False,True):
        for name,(_,duration,free,keys) in sheet.CLIPS.items():
            if not keys:
                continue
            steps = duration//sheet.STRIDE
            assert steps*sheet.STRIDE == duration
            heads = sheet.HEAD if free else [(0,0)]
            if not seated:
                rows.append((len(rotations),len(heads),steps))
            for k in range(steps+1):
                r,v,neck,face = pose(keys,k/max(1,steps),seated)
                if name=="angry" and keys[1][0]<=k/steps<=keys[-2][0]:
                    # Local +Y is the right palm normal. The back of the fist
                    # must face down during the wind-up, strike and withdrawal.
                    for hand in (BONE["handR"],LONG_ARM[-1]):
                        assert r[hand,2,1]>0
                for pitch,yaw in heads:
                    i = BONE["head"]
                    r[i] = face@euler(0,pitch,yaw)
                    v[i] = neck-r[i]@sheet.THROAT
                    rotations.append(r.copy())
                    translations.append(v.copy())
        if not seated:
            half = len(rotations)
    r,v = np.array(rotations),np.array(translations)
    assert len(r)==2*half and np.isfinite(v).all() and np.allclose(np.linalg.det(r),1)
    assert np.allclose(r[:,LEGS],np.repeat(r[[0,half]][:,LEGS],half,axis=0))
    assert np.allclose(v[:,LEGS],np.repeat(v[[0,half]][:,LEGS],half,axis=0))
    for start,width,steps in rows:
        for base in (0,half):
            a,b = base+start,base+start+width*(steps+1)
            for track in (r,v):
                x = track[a:b].reshape(steps+1,width,len(JOINTS),-1)
                assert np.allclose(x[:,:,1:],x[:,:1,1:])
                assert np.allclose(track[a],track[base])
                if start != rows[1][0]:
                    assert np.allclose(track[b-width],track[base])
    return encode_iqm([REFERENCE],SOURCE[4],SOURCE[5],JOINTS,(r,v)),half,rows
