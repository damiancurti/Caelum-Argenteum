"""Export compact gameplay clips from the reviewed social performance bank."""
import re
import sys
import models
from motion import (BONE, LEGS, LEFT_CURL, LEFT_THUMB, LEFT_TIP, CURL, INDEX, JOINTS, LONG_ARM, LONG_CURL, LONG_INDEX,
                    LONG_THUMB, REFERENCE, ROOT, SOURCE, THUMB, TIPS, encode_iqm,
                    euler, np, pose, read_rig, sheet)

sys.path.insert(0,str(ROOT/"assets/validation_1155"))
import smoking
smoking.register(sheet)

CAST = (*sheet.CAST, 'PrisonerUnitario', 'PrisonerFederal', 'PrisonerBestia', 'PrisonerTarot')
SRC = ROOT / 'src'
FOLDER = 'models/caelum/social/'


def animation():
    rotations, translations, starts, lengths = [], [], [], []
    for seated in (False, True):
        for cue in [*sheet.CLIPS, 'cross_yes', 'cross_no']:
            name = cue.removeprefix('cross_')
            _, duration, _, keys = sheet.CLIPS[name]
            steps = duration // sheet.STRIDE
            if not seated:
                starts.append(len(rotations))
                lengths.append(steps)
            for k in range(steps+1):
                folded = name != cue
                r,v,neck,face = pose(sheet.CLIPS['cross'][3] if folded else keys or sheet.CLIPS['rest'][3],
                                     1 if folded else k/max(1,steps),seated)
                idx = sheet.NOD[k] if name=='yes' else sheet.SHAKE[k] if name=='no' else 0
                r[BONE['head']] = face @ euler(0,*sheet.HEAD[idx])
                v[BONE['head']] = neck - r[BONE['head']] @ sheet.THROAT
                if cue=='smoke':
                    smoking.pose(r,v,sheet,BONE,models.CARDS[2],euler)
                rotations.append(r)
                translations.append(v)
        if not seated:
            half = len(rotations)
    assert len(rotations)==2*half
    # Reuse the actual player idle and gait, including extra finger transforms.
    for k in range(34):
        r,v = read_rig('motion', k)[1]['seat']
        r,v = r.copy(),v.copy()
        for track in (r,v):
            track[[CURL,THUMB,INDEX,LONG_CURL,LONG_INDEX,LONG_THUMB,*TIPS.values()]] = track[BONE['handR']]
            track[[LEFT_CURL,LEFT_THUMB,LEFT_TIP]] = track[BONE['handL']]
            track[LONG_ARM] = track[[BONE[limb+'R'] for limb in ('arm','fore','hand')]]
        rotations.append(r)
        translations.append(v)
    # Composite upper-body acting over each live gait phase. The pelvic
    # displacement carries the upper body. Feet stay on the original gait.
    for k in range(8):
        ri, vi = rotations[half*2+14+k], translations[half*2+14+k]
        for j in range(half):
            r = rotations[j].copy()
            v = translations[j]+vi[BONE['pelvis']]
            r[LEGS],v[LEGS] = ri[LEGS],vi[LEGS]
            rotations.append(r)
            translations.append(v)
    return (encode_iqm([REFERENCE],SOURCE[4],SOURCE[5],JOINTS,
                       (np.array(rotations), np.array(translations))),half,starts,lengths)


def uniforms(files):
    """Restore the bare sleeve bind. Exclude shield, sword and weapon grip."""
    from scipy.spatial import cKDTree
    from character_mesh_frames import read_model
    bind, ids, weights = models.fit(0,'shirt')
    base = len(ids)
    rows = []
    for face in range(4):
        body,head,hands,_ = read_model((SRC/f'models/caelum/troops/woven_uniform{face}_blade.md3').read_bytes())
        end = int(np.flatnonzero(body.uv[:,1]>=.5)[0])
        assert end+189==len(body.uv) and base==1325
        body.uv = body.uv[:end]
        body.faces = body.faces[np.max(body.faces,axis=1)<end]
        p = body.positions[0][:end].copy()
        p[:base] = bind.positions[0]
        body.positions = [p]
        joint, weight = models.rigid(end,BONE['chest'])
        joint[:base],weight[:base] = ids,weights
        for part,start,stop in [('trousers',base,base+133),('boots',base+133,base+279),('belt',base+279,base+359)]:
            shape,index,w = models.fit(0,part)
            nearest = cKDTree(shape.positions[0]).query(p[start:stop])[1]
            joint[start:stop],weight[start:stop] = index[nearest],w[nearest]
        accessories = np.arange(end)>=base+359
        joint[accessories & (p[:,2]>=138),0] = BONE['head']
        for side,sign in [('R',-1),('L',1)]:
            joint[accessories & (p[:,2]<138) & (p[:,1]*sign>16),0] = BONE['arm'+side]
        files[FOLDER+f'guard{face}.iqm'] = encode_iqm([body],joint,weight,JOINTS)
        assert hands.shader.endswith('/hskin0.png')
        rows.append(f"""        case {face}:
            A_ChangeModel('None',0,"models/caelum/social",'guard{face}.iqm',0,"models/caelum/troops",'uniform{face}.png');
            A_ChangeModel('None',1,"models/caelum/rig/portraits/players/tuck",'head0_{face}.iqm',1,"models/caelum/portraits/players",'head0_{face}_0.png');
            break;""")
    return '\n'.join(rows)


def export():
    files = {}
    previous = models.PRIVATE
    models.PRIVATE = FOLDER
    try:
        names, count, commands, seat, cards = models.figures(files, CAST)
    finally:
        models.PRIVATE = previous
    files[FOLDER+'motion.iqm'],half,starts,lengths = animation()
    smoking_index = list(sheet.CLIPS).index("smoke")
    lines = smoking.prop(files,models,JOINTS,models.CARDS[2],encode_iqm)
    smoking.save_motion(files,lines,starts[smoking_index],half,lengths[smoking_index])
    definition = ['Model CaelumSocialBody {',f'Path "{FOLDER[:-1]}"',
                  'CorrectPixelStretch ModelsAreAttachments DontCullBackFaces NoInterpolation']
    definition.extend(f'Model {i} "players/b0_shirt.iqm"' for i in range(count+1))
    definition.append('Animation 0 "motion.iqm"')
    definition.extend(f'FrameIndex QS00 A {i} 0' for i in range(1,count+1))
    labels = []
    for frame in range(half*10+34):
        bank,letter = divmod(frame,26)
        sprite = f"Q{'ST'[bank//256]}{bank%256:02X}"
        if not letter:
            labels.append(f'Bank{bank}: {sprite} A -1; Stop;')
        definition.append(f'FrameIndex {sprite} {chr(65+letter)} 0 {frame}')
    files['caelum/data/social.modeldef'] = '\n'.join([*definition,'}','']).encode()
    def values(seq):
        return ','.join(map(str,seq))
    cues = '\n'.join(f'    const G_{cue.upper()} = {i};' for i,cue in enumerate(sheet.CLIPS))
    original = (SRC/'caelum/data/resident_models.modeldef').read_text()
    scales = [re.search('Model Caelum'+n+r'\s*\{[^}]*?\bScale\s+(\S+)',original)[1] for n in CAST]
    cases = []
    for i,n in reversed(list(enumerate(CAST))):
        cases.append(f"        if(a is 'Caelum{n}'" + (f" || a is 'CaelumPassive{n}'" if i<4 else '')+f')return {i};')
    files['caelum/data/CaelumSocialMesh.zs'] = f"""// Generado por assets/validation_1147/social.py.
class CaelumGestures : Object
{{
{cues}
    const Count = {len(sheet.CLIPS)};
    const Stride = {sheet.STRIDE};
    const Half = {half};
    const FirstPlayer = {len(CAST)};
    static int Length(int cue)
    {{
        static const int steps[] = {{{values(lengths)}}};
        return steps[cue]*Stride;
    }}
    static int Sample(int cue,int age,bool seated)
    {{
        static const int offsets[] = {{{values(starts)}}};
        return offsets[cue]+Clamp(age,0,Length(cue))/Stride+(seated?Half:0);
    }}
    static int Resident(Actor a)
    {{
{chr(10).join(cases)}
        return -1;
    }}
    static double Ratio(int i)
    {{
        static const double ratios[] = {{{values(scales)}}};
        return ratios[i];
    }}
}}

class CaelumSocialMesh : CaelumTownFigure
{{
    override void Present() {{}}
    States
    {{
    {chr(10).join(labels)}
    }}
    void OutfitLook(int look)
    {{
        switch(look)
        {{
{commands}
        }}
    }}
    void Uniform(int face)
    {{
        switch(face)
        {{
{uniforms(files)}
        }}
        A_ChangeModel('None',2,"models/caelum/social/players",'b0_hands.iqm',2,"models/caelum/portraits/players",'hskin0.png');
        for(int i=3;i<8;i++)A_ChangeModel('None',i,"models/caelum/social",'guard0.iqm',i,"models/caelum/troops",'uniform0.png',CMDL_HIDEMODEL);
    }}
    void Stool(bool sit)
    {{
        {seat}
    }}
    void Cards(bool show)
    {{
        {cards}
    }}
}}
""".encode()
    return files


if __name__ == '__main__':
    for name, content in export().items():
        target = SRC / name
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(content)
