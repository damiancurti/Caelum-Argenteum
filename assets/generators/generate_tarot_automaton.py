"""Build the owned articulated automaton mesh, native MD3 frames and registrations.

No renderer, Blender or external assets are required. The studio and the native model share
the project's shader generator and owned material atlases. The original ramp remains in the source set.
DESIGN.json is the editable art source;
the neutral OBJ is included for conventional mesh editors. --check is read-only.
"""
from pathlib import Path
import argparse
import hashlib
import json
import math
import struct

from automaton_forge import PALETTE, create_parts

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "assets/source/art/tarot_automaton"
RUNTIME = "src/models/caelum/tarot/automaton"


def rotate(point, pivot, degrees, axis=0):
    value = [point[i] - pivot[i] for i in range(3)]
    a, b = ((1, 2), (2, 0), (0, 1))[axis]
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    value[a], value[b] = value[a] * c - value[b] * s, value[a] * s + value[b] * c
    return tuple(value[i] + pivot[i] for i in range(3))


def poses(parts, design):
    g = design['geometry']; output=[]; labels=[]
    for action, options in design['motion'].items():
        for sample in range(options['frames']):
            pose={}; phase=math.tau*sample/options['frames']
            for name, mesh in parts.items():
                points=list(mesh.vertices)
                side=1 if name.startswith('left') or name=='shield' else -1
                if action=='walk':
                    angle=math.sin(phase)*options['hip_degrees']*side
                    if name.endswith(('_thigh','_shin','_foot')):
                        if name.endswith(('_shin','_foot')):
                            points=[rotate(v,(side*g['leg_x'],g['knee_y'],0),max(0,math.sin(phase)*side)*options['knee_degrees']) for v in points]
                        points=[rotate(v,(side*g['leg_x'],g['hip_y'],0),angle) for v in points]
                    elif name.endswith(('_arm','_forearm','_hand')) or name in ('shield','mace'):
                        points=[rotate(v,(side*g['shoulder_x'],g['shoulder_y'],0),-angle*.5) for v in points]
                    points=[(x,y+options['bob_mu']*(1-math.cos(2*phase)),z) for x,y,z in points]
                if action=='attack' and name in ('right_arm','right_forearm','right_hand','mace'):
                    # The weapon and the fingers share a wrist pivot. At the
                    # combat midpoint the head, not the pommel, leads the blow.
                    if name in ('right_hand','mace'):
                        handle=(g['mace_bottom'][0],g['hand_y'],g['mace_bottom'][2])
                        points=[rotate(v,handle,options['wrist_degrees'][sample]) for v in points]
                    points=[rotate(v,(-g['shoulder_x'],g['shoulder_y'],0),options['arm_degrees'][sample]) for v in points]
                if action=='guard':
                    shoulder=(g['shoulder_x'],g['shoulder_y'],0)
                    elbow=(g['shoulder_x'],g['elbow_y'],0)
                    grip=(g['shoulder_x'],g['hand_y'],g['shield_grip_depth'])
                    angles=options['shoulder_degrees'],options['elbow_degrees']
                    def forearm(v):
                        return rotate(rotate(v,elbow,angles[1],2),shoulder,angles[0])
                    if name=='left_arm':
                        points=[rotate(v,shoulder,angles[0]) for v in points]
                    elif name=='left_forearm':
                        points=[forearm(v) for v in points]
                    elif name in ('shield','left_hand'):
                        # Counter-rotate the wrist to keep the shield face normal to the threat.
                        delta=[a-b for a,b in zip(forearm(grip),grip)]
                        points=[tuple(a+b for a,b in zip(v,delta)) for v in points]
                if action=='inactive' and name=='head':points=[rotate(v,(0,78,0),18) for v in points]
                if action=='fallen':points=[rotate(v,(0,0,0),options['degrees'][sample]) for v in points]
                pose[name]=points
            floor=min(v[1] for points in pose.values() for v in points)
            pose={name:[(z,x,y-floor) for x,y,z in points] for name,points in pose.items()}
            output.append(pose);labels.append((action,sample))
    return output,labels


def fixed(text,length):
    value=text.encode('ascii')
    if len(value)>=length:raise ValueError(f'Text exceeds MD3 field: {text}')
    return value+b'\0'*(length-len(value))


def unit_normal(vertices):
    a,b,c=vertices;u=[b[i]-a[i] for i in range(3)];v=[c[i]-a[i] for i in range(3)]
    n=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
    length=math.sqrt(sum(x*x for x in n))
    return tuple(x/length for x in n) if length else (0,0,1)


def normal(n):
    lat=round(math.atan2(n[1],n[0])*128/math.pi)&255
    lng=round(math.acos(max(-1,min(1,n[2])))*128/math.pi)&255
    return (lat<<8)|lng


def export_md3(parts, frames, design):
    surfaces=[];stats=[]
    # Batch by material, bounded by MD3 vertex limits, rather than one draw per
    # mechanical joint. Editable source modules and rigid articulation remain.
    batches=[]
    for material,path in design['materials'].items():
        indices=[];triangles=[];lookup={}
        for name,mesh in parts.items():
            for mat,face in mesh.faces:
                if design['surface_groups'][mat]!=material:continue
                row=[]
                for i in face:
                    key=(name,i-1)
                    if key not in lookup:
                        lookup[key]=len(indices)
                        indices.append(key)
                    row.append(lookup[key])
                triangles.extend((row[0],row[k],row[k+1]) for k in range(1,len(row)-1))
        if len(indices)>4096 or len(triangles)>8192:raise ValueError('MD3 batch limit exceeded')
        if indices:batches.append((material,path,indices,triangles))
    for number,(material,path,indices,triangles) in enumerate(batches):
            tri=b''.join(struct.pack('<3I',*t) for t in triangles)
            skin=struct.pack('<64sI',fixed(path,64),0)
            uv=b''.join(struct.pack('<2f',parts[name].uvs[i][0],1-parts[name].uvs[i][1]) for name,i in indices)
            vertex=bytearray()
            for frame in frames:
                positions=[frame[name][i] for name,i in indices]
                sums=[[0.,0.,0.] for _ in indices]
                for face in triangles:
                    direction=unit_normal([positions[j] for j in face])
                    for j in face:
                        for k in range(3):sums[j][k]+=direction[k]
                for (name,i),vector in zip(indices,sums):
                    norm=math.sqrt(sum(x*x for x in vector)) or 1.
                    xyz=[round(x*64) for x in frame[name][i]]
                    if any(not -32768<=x<=32767 for x in xyz):raise ValueError('MD3 coordinate overflow')
                    vertex.extend(struct.pack('<3hH',*xyz,normal([x/norm for x in vector])))
            a=108;b=a+len(tri);c=b+len(skin);d=c+len(uv);end=d+len(vertex)
            header=struct.pack('<4s64s10I',b'IDP3',fixed(f'{material}_{number}',64),0,len(frames),1,len(indices),len(triangles),a,b,c,d,end)
            surfaces.append(header+tri+skin+uv+vertex)
            stats.append(dict(modules=sorted(set(name for name,i in indices)),material=material,vertices=len(indices),triangles=len(triangles)))
    frame_headers=bytearray();bounds=[]
    for i,frame in enumerate(frames):
        points=[v for values in frame.values() for v in values]
        lo=[min(v[j] for v in points) for j in range(3)];hi=[max(v[j] for v in points) for j in range(3)]
        radius=max(math.sqrt(sum(x*x for x in v)) for v in points)
        frame_headers.extend(struct.pack('<10f16s',*lo,*hi,0,0,0,radius,fixed(f'pose{i:02}',16)))
        bounds.append(dict(min=lo,max=hi))
    start=108+len(frame_headers);end=start+sum(map(len,surfaces))
    header=struct.pack('<4sI64s9I',b'IDP3',15,fixed('Caelum automaton #1197',64),0,len(frames),0,len(surfaces),0,108,start,start,end)
    return header+frame_headers+b''.join(surfaces),stats,bounds


def verify_grip(frames,labels,design):
    # In neutral the tip and pommel are the highest and lowest points.
    rest=frames[labels.index(('idle',0))]
    ends=[extreme(range(len(rest['mace'])),key=lambda i:rest['mace'][i][2]) for extreme in (min,max)]
    for frame in frames:
        for index in ends:
            for hand,anchor in zip(frame['right_hand'],rest['right_hand'],strict=True):
                delta=math.dist(hand,frame['mace'][index])-math.dist(anchor,rest['mace'][index])
                if abs(delta)>1e-6:raise ValueError('The hand slipped along the handle')
    for frame in frames:
        for anchor in (0,len(rest['shield'])//2,-1):
            for hand,point in zip(frame['left_hand'],rest['left_hand'],strict=True):
                delta=math.dist(hand,frame['shield'][anchor])-math.dist(point,rest['shield'][anchor])
                if abs(delta)>1e-6:raise ValueError('Shield and fingers separated')
    guard=frames[labels.index(('guard',0))]['shield']
    travel=[[a-b for a,b in zip(u,v)] for u,v in zip(guard,rest['shield'])]
    if travel[0][0]<=0 or travel[0][1]>=0 or max(math.dist(d,travel[0]) for d in travel)>1e-6:
        raise ValueError('Shield must move forward and inward while staying upright')
    # The actor resolves its blow at half of AttackDuration.
    hit=frames[labels.index(('attack',design['motion']['attack']['frames']//2))]
    if hit['mace'][ends[1]][0]<=hit['mace'][ends[0]][0]:
        raise ValueError('The pommel leads the attack')


def surfaces():
    # Share the studio's original finish recipes and the campaign's local atlas paths.
    import sys
    sys.path.insert(0, str(ROOT))
    from assets.validation_1182 import pack
    recipes={key:r for labels,*r in json.loads((ROOT/"assets/validation_1177/surfaces.json").read_bytes())["finishes"]
             for key in labels.split()}
    palette={key:([((int(color[i:i+2],16))/255)**2.2 for i in (0,2,4)],recipes[recipe])
             for key,(color,recipe) in PALETTE.items()}
    shader="shaders/chapter/automaton.fp"
    lines=[f'material texture "{RUNTIME[4:]}/finish.png"', "{"]
    for key,(_,_,path,digest) in pack.atlas.items():
        tex=path[4:] if path.startswith("src/") else f"models/caelum/chapter/{key}.png"
        if hashlib.sha256((ROOT/"src"/tex).read_bytes()).hexdigest()!=digest:
            raise ValueError(f"Changed material atlas: {tex}")
        lines.append(f'    texture {key}Tex "{tex}"')
    lines.extend([f'    shader "{shader}"', "}"])
    return {RUNTIME+"/finish.png":(ROOT/"src/models/caelum/chapter/Domingo.png").read_bytes(),
            "src/"+shader:pack.shader(palette).encode(),
            "src/caelum/data/automaton.gldefs":("\n".join(lines)+"\n").encode()}


def generated():
    raw=(SOURCE/'DESIGN.json').read_bytes().replace(b'\r\n',b'\n');design=json.loads(raw)
    parts=create_parts(design);frames,labels=poses(parts,design)
    verify_grip(frames,labels,design)
    md3,stats,bounds=export_md3(parts,frames,design)
    model=['// Autómata original; generado desde DESIGN.json.', 'Model CaelumAutomatonModelBody','{',
           '    Path "models/caelum/tarot/automaton"','    Model 0 "automaton.md3"','    Scale 1 1 1',
           '    CorrectPixelStretch','    DontCullBackFaces']
    textures=[];states=['// Apariencia mecánica; el control de combate se integra por separado.',
        'class CaelumAutomatonModelBody : Actor','{',
        f'    Default {{ Radius {design["radius"]}; Height {design["height"]}; RenderRadius 112; +NOINTERACTION +NOGRAVITY }}',
        '    States','    {','    Spawn:','        Goto Inactive;']
    for index,(action,sample) in enumerate(labels):
        letter=chr(65+index);options=design['motion'][action]
        model.append(f'    FrameIndex TAM0 {letter} 0 {index}')
        textures.append(f'Sprite "TAM0{letter}0", 1, 1 {{ Patch "graphics/caelum/bull_invisible.png", 0, 0 }}')
        if sample==0:states.append(f'    {action.title()}:')
        states.append(f'    F{index}:')
        last=sample==options['frames']-1
        states.append(f'        TAM0 {letter} {options["sample_tics"] if not last or options["loop"] else -1};')
        if last:states.append(f'        Goto {action.title()};' if options['loop'] else '        Stop;')
    model.append('}');states.extend(['    }','}'])
    output={RUNTIME+'/automaton.md3':md3,
        RUNTIME+'/iron-painted-ramp.png':(SOURCE/'iron-painted-ramp.png').read_bytes(),
        'src/caelum/data/tarot_automaton.modeldef':('\n'.join(model)+'\n').encode(),
        'src/caelum/data/tarot_automaton.textures':('\n'.join(textures)+'\n').encode(),
        'src/caelum/core/CaelumAutomatonModelBody.zs':('\n'.join(states)+'\n').encode()}
    output.update(surfaces())
    obj=['# Original Caelum Argenteum automaton; editable neutral pose. OBJ Y is up.']
    offset=0
    for name,mesh in parts.items():
        obj.append('o '+name)
        obj.extend('v '+' '.join(f'{x:.6f}' for x in v) for v in mesh.vertices)
        obj.extend('vt '+' '.join(f'{x:.6f}' for x in uv) for uv in mesh.uvs)
        material=None
        for mat,face in mesh.faces:
            if material!=mat:obj.append('usemtl '+design['materials'][design['surface_groups'][mat]]);material=mat
            obj.append('f '+' '.join(f'{i+offset}/{i+offset}' for i in face))
        offset+=len(mesh.vertices)
    output['assets/source/art/tarot_automaton/automaton.obj']=('\n'.join(obj)+'\n').encode()
    manifest=dict(issue=1197,author=design['author'],provenance='Original project geometry. Caelum studio finish recipes and unmodified project atlases. Mechanical modules shared with station 91. Original #440 dimensions and #1127 melee timing retained. No third-party or development-IWAD art.',
        design_sha256=hashlib.sha256(raw).hexdigest(),frames=[dict(action=a,sample=s,**b) for (a,s),b in zip(labels,bounds)],surfaces=stats,
        materials={path:hashlib.sha256(output.get('src/'+path) or (ROOT/'src'/path).read_bytes()).hexdigest() for path in design['materials'].values()},
        outputs={path:hashlib.sha256(blob).hexdigest() for path,blob in output.items()})
    output['assets/source/art/tarot_automaton/manifest.json']=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode()
    return output


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check',action='store_true');args=parser.parse_args()
    outputs=generated();stale=[]
    for name,blob in outputs.items():
        path=ROOT/name
        if args.check:
            if not path.exists():
                stale.append(name)
                continue
            actual=path.read_bytes()
            if path.suffix.lower() in {'.obj','.json','.zs','.modeldef','.textures','.fp','.gldefs'}:actual=actual.replace(b'\r\n',b'\n')
            if actual!=blob:stale.append(name)
        else:path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(blob)
    if stale:raise SystemExit('Stale automaton outputs: '+', '.join(stale))
    print(f'Automaton: {len(outputs)} deterministic outputs {"verified" if args.check else "written"}.')


if __name__=='__main__':main()
