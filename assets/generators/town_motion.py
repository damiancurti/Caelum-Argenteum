"""Generate non-combat town gestures on the existing rigid IQM skeleton."""
from pathlib import Path
from struct import unpack_from
from types import SimpleNamespace
import json
import numpy as np
from scipy.spatial.transform import Rotation
from player_iqm import encode_iqm
from held_weapon_geometry import geometry
from held_pose_rig import bend as grip_chain

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "assets/source/art/town_1060/gestures.json"


def clips(joints):
    base = (ROOT / "src/models/caelum/rig/motion.iqm").read_bytes()
    s = unpack_from("<27I", base, 16)
    assert s[13] == len(joints) == s[15] and s[20] == len(joints)*7
    buffers = {}
    for a in range(s[7]):
        key, _, fmt, channels, offset = unpack_from("<5I", base, s[9]+20*a)
        buffers[key] = np.frombuffer(base, "<f4" if fmt == 7 else "u1", s[8]*channels, offset).reshape(-1, channels)
    part = SimpleNamespace(positions=[buffers[0]], uv=buffers[1],
                           faces=np.frombuffer(base, "<u4", 3*s[10], s[11]).reshape(-1,3))
    poses = [unpack_from("<iI20f", base, s[16]+88*i) for i in range(len(joints))]
    assert all(p[:2] == (-1, 127) for p in poses)
    table = np.array(poses)
    raw = np.frombuffer(base, "<u2", s[19]*s[20], s[21]).reshape(s[19], -1, 7)
    original = table[:,2:9] + raw*table[:,12:19]
    mat = Rotation.from_quat(original[:,:,3:].reshape(-1,4)).as_matrix().reshape(s[19], -1, 3, 3)
    design = json.loads(SOURCE.read_bytes())
    count = design["samples"]
    first = design["first"]
    matrices = list(mat[:first])
    offsets = list(original[:first,:,:3])
    for key, spec in design["poses"].items():
        prop = design["tools"].get(key)
        if prop:
            # Match the player's closed fist and bent sleeve in their bind pose.
            arm = grip_chain("players", prop["grip"], -1, 1, False)
            shoulder, hinge, wrist = (p[0] for _, p, _ in arm)
        for n in range(count):
            # Periodic cosine interpolation keeps every seam at rest.
            t = n * (len(spec)-1) / count
            mix = (1-np.cos((t-int(t))*np.pi))/2
            a, b = np.array(spec[int(t)]), np.array(spec[int(t)+1])
            lift, bend, turn, other, elbow, hand, pitch, yaw, lean = a+(b-a)*mix
            r = np.broadcast_to(np.eye(3),(len(joints),3,3)).copy()
            v = np.zeros((len(joints),3))
            def rotate(labels, center, axis, angle):
                axis_rotation = Rotation.from_euler(axis, angle, degrees=True).as_matrix()
                for name in labels:
                    idx = joints.index(name)
                    r[idx] = axis_rotation @ r[idx]
                    v[idx] = axis_rotation @ (v[idx]-center)+center
            for tag, side, extension, flexion, inward in [('R',-1,lift,bend,turn), ('L',1,other,elbow,hand)]:
                if tag == 'R' and prop:
                    chain = ['singlearmR','singleforeR','singlehandR']
                    angles = prop["wrist_pitch"]
                    angle = angles[int(t)]*(1-mix)+angles[int(t)+1]*mix
                    rotate(chain[2:], wrist, 'y', -angle)
                    rotate(chain[1:], hinge, 'y', -flexion)
                    rotate(chain, shoulder, 'y', -extension)
                    rotate(chain, shoulder, 'z', inward)
                    continue
                chain = ['arm'+tag, 'fore'+tag, 'hand'+tag]
                rotate(chain[1:], (1,side*27,108), 'y', -flexion)
                rotate(chain, (0,side*19.4,131), 'y', -extension)
                rotate(chain, (0,side*19.4,131), 'z', -side*inward)
            rotate(['head','neck'], (0,0,138), 'y', pitch)
            rotate(['head','neck'], (0,0,138), 'z', yaw)
            rotate(['head','neck','chest','spine','armR','foreR','handR','armL','foreL','handL',
                    'singlearmR','singleforeR','singlehandR'], (0,0,88), 'y', lean)
            matrices.append(r)
            offsets.append(v)
    bank = np.array(matrices), np.array(offsets)
    return encode_iqm([part], buffers[4], buffers[5], joints, bank), design


def tool(model, slot):
    # All props are attached to the right palm and use the garment palette.
    g = model()
    j = "handR"
    if slot == "hammer":
        spec = json.loads(SOURCE.read_bytes())["tools"][slot]
        axes, _, palms, _ = geometry(spec["grip"])
        j = "singlehandR"
        butt, eye = spec["butt"], spec["eye"]
        radius = spec["radius"]
        # Work in palm coordinates. The long axis passes through the finger curl.
        g.cord(5, [(butt,0,0),(eye+3.3,0,0)], radius, j, 14)
        g.bead(5,(butt,0,0),(1.4,1.85,1.85),j)
        for position in [butt+1.8,7.6,eye-3.9]:
            g.cord(3 if position>10 else 2,[(position-.37,0,0),(position+.37,0,0)],radius+.16,j,12)
        # A square striking face, chamfered cheeks and a tapered cross peen.
        corners=[(-.75,-1),(.75,-1),(1,-.75),(1,.75),(.75,1),(-.75,1),(-1,.75),(-1,-.75),(-.75,-1)]
        rings=[(-9,0,0),(-9,2.9,2.9),(-8.5,3.3,3.3),(-6,3.3,3.3),
               (-4,2.8,2.8),(2.8,3.4,3.2),(7.6,1.2,3.2),(8,.85,3),(8,0,0)]
        g.patch(6,[[(eye+a*x,b*y,z) for x,y in corners] for z,a,b in rings],j)
        g.cord(5,[(eye+2.9,0,0),(eye+3.5,0,0)],radius,j,12)
        g.bead(5,(eye+3.5,0,0),(.24,radius,radius),j)
        g.xyz = np.asarray(g.xyz) @ axes.T + palms[0]
    elif slot == "flask":
        g.bead(4, (6,-28,75), (5,5,6), j)
        g.cord(3, [(6,-28,78),(7,-28,89)], 2, j, 10)
        g.cord(5, [(7,-28,88),(7,-28,91)], 1.8, j, 10)
    elif slot == "purse":
        g.bead(5, (6,-28,74), (6,5,7), j)
        g.cord(3, [(6,-28,78),(7,-28,84)], 1.6, j)
    elif slot == "file":
        g.cord(5, [(5,-28,75),(8,-28,88)], 1.5, j, 10)
        g.cord(6, [(8,-28,88),(12,-28,104)], 1.2, j)
    return g.model()
