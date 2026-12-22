"""Bake single-surface troops from the owned modular sculpts, respecting the saved uniform face."""
import json
import re
from functools import lru_cache
from io import BytesIO

import numpy as np
from PIL import Image, ImageColor

from character_mesh_frames import ROOT, Surface, encode, read_model
from generate_resident_models import Attachment
from port_troop_rifle import posed_body, posed_gun, sleeve_joints
from sculpted_character_art import MATERIALS, Sculpt, paint, surfaces

SRC=ROOT/'src'
PLAYERS=SRC/'models/caelum/players'
OUT=SRC/'models/caelum/troops'
DESIGN=json.loads((ROOT/'assets/source/art/port_troops_985/design.json').read_bytes())
GUARD_FRAMES=json.loads((ROOT/'assets/source/art/port_597/REGISTRATION.json').read_bytes())['poses']
MATERIAL_IDS={material:i for i,material in enumerate(MATERIALS)}
SHADER='models/caelum/troops/'


@lru_cache(maxsize=36)
def model(stem):
    return read_model((PLAYERS/(stem+'.md3')).read_bytes())


def compact(s,cell,gear=False):
    """Cluster in bind space so topology and eye placement stay consistent through all 33 poses."""
    points=s.positions[0]
    uv=s.uv
    if gear:
        mat=(uv[:,0]>.5).astype(int)+2*(uv[:,1]>.5).astype(int)
    else:
        mat=np.clip((uv[:,0]*8).astype(int),0,7)+8*np.clip((uv[:,1]*4).astype(int),0,3)
    widths=np.full(len(points),cell,dtype=float)
    if not gear:
        eye=np.isin(mat,[MATERIAL_IDS[k] for k in ('ivory','iris','pupil','glint','brow','lip')])
        widths[eye]=.85
        orbit=(points[:,0]>5)&(np.abs(points[:,1])>3)&(points[:,2]>154)&(points[:,2]<162)
        widths[orbit]=np.minimum(widths[orbit],1.25)
    grid=np.rint(points/widths[:,None]).astype(int)
    keys=np.column_stack((mat,np.rint(widths*100),grid))
    _,ids=np.unique(keys,axis=0,return_inverse=True)
    count=np.bincount(ids)
    pos=np.zeros((len(s.positions),len(count),3))
    for out,frm in zip(pos,s.positions):np.add.at(out,ids,frm)
    pos/=count[None,:,None]
    tex=np.zeros((len(count),2));np.add.at(tex,ids,uv);tex/=count[:,None]
    faces=ids[s.faces]
    keep=np.all(faces!=np.roll(faces,1,axis=1),axis=1)
    faces=faces[keep]
    _,indices=np.unique(np.sort(faces,axis=1),axis=0,return_index=True)
    faces=faces[np.sort(indices)]
    valid,local=np.unique(faces,return_inverse=True)
    return Surface(pos[:,valid],local.reshape(-1,3),tex[valid],s.shader)


def attire(role):
    m=Sculpt()
    def button(x,y,z,material='brass',radius=1.25):
        m.oval('torso',material,(x,y,z),(.9,radius,radius),8,4)
    if role=='bandit':
        m.loft('torso','sash',[(132,0,0,13,13),(138,-1,0,12,14),(143,-1,0,8,10)],12)
        m.patch('torso','sash',[(13,-6,137),(14,6,137),(16,5,125),(15,-1,117)],(17,1,128))
        for side in (-1,1):
            m.oval('arm','metal',(0,side*21,131),(9.4,8.5,5.3),10,5)
            m.patch('torso','leather',[(10,side*9,134),(10,side*18,128),(15,side*13,106),(15,side*3,108)],(16,side*9,119))
    else:
        m.loft('head','cloth',[(162,0,0,13.1,12.2),(165.8,-.35,0,13.2,12.6),(172,-1.25,0,12.3,12.3),(174,-1.25,0,10.7,11.4)],16)
        m.loft('head','seam',[(161.9,.1,0,13.4,12.4),(164.8,-.15,0,13.45,12.7)],16)
        m.oval('head','dark',(7.6,0,162.3),(8.4,9.9,.94),12,4)
        m.oval('head','brass',(13,0,165.6),(.75,1.38,1.55),8,4)
        for z in (104,113,122,131):button(14.8,.7,z)
        for side in (-1,1):
            m.oval('arm','trim' if role=='subcaptain' else 'seam',(0,side*20,136),(6.8,5.9,1.65),8,4)
        if role=='subcaptain':
            for z in (120,123):
                m.sweep('torso','brass',[(13.8,3,z,1,.8),(15.3,9,z-2,.8,.7),(11.5,16,z+2,.7,.7)],6)
    return m


def joined(rows,shader):
    positions=[];faces=[];uv=[];offset=0
    for s,region in rows:
        positions.append(s.positions);faces.append(s.faces+offset)
        tile=s.uv.copy()
        if region==0:tile[:,1]*=.5
        else:
            tile[:,0]=((region-1)+np.clip(tile[:,0],0,1))/3
            tile[:,1]=.5+.5*np.clip(tile[:,1],0,1)
        uv.append(tile);offset+=len(tile)
    return Surface(np.concatenate(positions,axis=1),np.concatenate(faces),np.concatenate(uv),shader)


@lru_cache(maxsize=22)
def compact_parts(stem,cell,gear=False):
    return tuple(compact(s,cell,gear) for s in model(stem))


def equipment_stems(role):
    return ['w5_1' if role=='bandit' else 'w0_1','w2_1','s1']


def bake(role,face):
    key=role+str(face)
    color,hair=[ImageColor.getrgb(v) for v in DESIGN['faces'][face]]
    def scaled(col,k):return tuple(round(v*k) for v in col)
    palette={k:ImageColor.getrgb(v) for k,v in DESIGN[role].items()}
    palette.update(skin=color,lip=scaled(color,.69),cheek=scaled(color,.86),ear=scaled(color,.89),
                   hair=hair,hairlight=scaled(hair,1.13),brow=scaled(hair,.76))
    atlas=Image.new('RGB',(768,512))
    atlas.paste(Image.open(BytesIO(paint(palette))).resize((768,256)),(0,0))
    gear=equipment_stems(role)
    for i,n in enumerate(gear):
        im=Image.open(PLAYERS/'gear'/(n+'.png')).convert('RGB').resize((256,256),Image.Resampling.LANCZOS)
        atlas.paste(im,(i*256,256))
    atlas.save(OUT/(key+'.png'),compress_level=9)
    models,height=assemble(role,face)
    for name,mesh in models.items():
        (OUT/(name+'.md3')).write_bytes(encode(name,[mesh]))
        print(name,len(mesh.uv),len(mesh.faces),flush=True)
    return height


def assemble(role,face,portrait=False):
    """Share the cap, rifle, shield, uniform and body animation across both exports."""
    key=role+str(face)
    gear=equipment_stems(role)
    models={}
    parts=[];rifle_body=[]
    for name,cell in [('b0_shirt',8.4),('b0_trousers',7.8),('b0_boots',6.7),('b0_belt',6),('b0_hands',3.5),(f'head0_{face}',4.5)]:
        if portrait and (name.startswith('head') or name=='b0_hands'):continue
        if name in ('b0_shirt','b0_hands'):
            offset=0
            for source in model(name):
                count=len(source.uv)
                joints=sleeve_joints()[offset:offset+count] if name=='b0_shirt' else np.sign(source.positions[0,:,1])
                rifle_body.append((compact(posed_body(source,name[3:],joints),cell),0))
                offset+=count
        else:rifle_body.extend((s,0) for s in compact_parts(name,cell))
        if portrait and name=='b0_shirt':
            parts.extend((s,0) for s in model('../held/players/single/b0_shirt'))
        else:parts.extend((s,0) for s in compact_parts(name,cell))
    # Retain hair below the cap, using the existing tucked silhouette.
    hair_stem=('hair0_3' if role=='bandit' else f'tuck/hair0_{face%3}')
    accessories=[]
    for strand in compact_parts(hair_stem,2.9 if role=='bandit' else 5):
        if role=='bandit':
            neutral=strand.positions[0].copy()
            crown=np.clip((neutral[:,2]-151)/12,0,1)
            neutral[:,:2]*=1+.09*crown[:,None]
            neutral[:,2]+=1.2*crown
            strand=Surface(Attachment(f'head0_{face}').rigid(neutral),strand.faces,strand.uv,strand.shader)
        accessories.append((strand,0))
    coat=attire(role)
    for joint,name in [('head',f'head0_{face}'),('torso','b0_shirt'),('arm','b0_shirt')]:
        pieces=[item for item in coat.parts if item.joint==joint]
        if not pieces:continue
        track=Attachment(name)
        transform=track.rigid if joint=='head' else track.fit
        accessories.extend((compact(s,2.1),0) for s in surfaces(pieces,'',lambda p:transform(p.vertices)))
    parts.extend(accessories);rifle_body.extend(accessories)
    originals=model('gear/w2_1')
    xyz=np.concatenate([s.positions[0] for s in originals])
    bore=xyz[xyz[:,0]>xyz[:,0].max()-2].mean(axis=0)-xyz[xyz[:,0]<xyz[:,0].min()+2].mean(axis=0)
    for gun in (False,True):
        choice=1 if gun else 0
        equipment=[(s,choice+1) for s in compact_parts('gear/'+gear[choice],4.8,True)]
        if gun:equipment=[(compact(posed_gun(s,bore),4.8,True),2) for s in originals]
        if portrait and not gun:equipment=[]
        if not gun and role!='bandit':
            equipment.extend((s,3) for s in compact_parts('gear/s1',8.8,True))
        name=key+('_rifle' if gun else '_blade')
        surf=joined((rifle_body if gun else parts)+equipment,SHADER+key+'.png')
        # Preserve separate impact and settle on the native eight-state fall.
        poses=surf.positions
        surf.positions=np.concatenate((poses,[(poses[13]+poses[14])*.5,(poses[14]+poses[15])*.5]))
        models[name]=surf
    return models,max(s.positions[0,:,2].max() for s,_ in parts)


def base_frames():
    frames={'DOID':{'A':0,'B':1},'DOWK':{'A':2,'B':3},
            'CAGN':dict(zip('ABCDEFGH',[18,19,20,21,22,22,18,18])),
            'CAGC':dict(zip('ABCDE',[26,27,28,28,26]))}
    # Includes native pain, wound-up attack, impact, recovery and progressive collapse.
    frames['DOMI']=dict(zip('ABCDEFGHIJKLMNOPQRSTUVWXYZ',[11,1,9,31,10,32,11,1,2,3,9,31,10,10,32,32,32,12,12,13,33,14,34,15,15,15]))
    return frames


def register(actor,role,face,frames,height,wardrobe=False):
    stem=role+str(face)
    # A dressed soldier already uses the registry's physiological scale. Base
    # Domingo states keep the older 0.409091 scale used by their sprite art.
    catalogue=ROOT/'src/caelum/character/CaelumAppearanceRegistry.zs'
    if wardrobe:
        code=catalogue.read_text('utf8')
        values=re.search(r'heights\[\]\s*=\s*\{([^}]+)',code)[1]
        scale=float(values.split(',')[1])/height
    else:
        port=(SRC/'caelum/world/CaelumPortData.zs').read_text('utf8')
        actor_data=(SRC/'caelum/world/CaelumPortDefender.zs').read_text('utf8')
        standing=float(re.search(r'const DEFENDER_HEIGHT = ([.\d]+)',port)[1])
        base_scale=float(re.search(r'(?m)^        Scale ([.\d]+);',actor_data)[1])
        scale=standing/(height*base_scale)
    blocks=[]
    for gun in (False,True):
        lines=[f'Model {actor}','{','    Path "models/caelum/troops"',f'    Model 0 "{stem}_{"rifle" if gun else "blade"}.md3"',
               f'    Skin 0 "{stem}.png"',f'    Scale {scale:.6f} {scale:.6f} {scale:.6f}','    CorrectPixelStretch','    DontCullBackFaces']
        for spr,letters in frames.items():
            for letter,id in letters.items():
                firing=spr in ('CAGN','CAGC') or (wardrobe and id in (18,19,20,21,22,26,27,28)) or actor=='CaelumTravelCarbineBandit'
                if firing==gun:
                    if actor=='CaelumTravelCarbineBandit' and spr in ('DOID','DOWK'):
                        id=18 if spr=='DOID' else (19 if letter=='A' else 20)
                    lines.append(f'    FrameIndex {spr} {letter} 0 {id}')
        if any('FrameIndex' in l for l in lines):blocks.append('\n'.join(lines+['}']))
    return blocks


def write_software_falls():
    # Software retains the accepted side views while hardware exposes three extra fall keys.
    reference=(SRC/'graphics/caelum/port-wardrobe.textures').read_text('utf8')
    aliases=[]
    for face in range(4):
        for dest,source in [('R','H'),('S','I'),('T','I')]:
            for angle in range(1,9):
                name=f'V9G{face}{source}{angle}'
                block=re.search(r'(?ms)^Sprite "'+name+r'".*?^}',reference)[0]
                aliases.append(block.replace(name,f'V9G{face}{dest}{angle}',1))
    (SRC/'graphics/caelum/troop-death.textures').write_bytes(('\n'.join(aliases)+'\n').encode())


def main():
    OUT.mkdir(exist_ok=True,parents=True);bindings=[];height={}
    for role in ('uniform','bandit','subcaptain'):
        for face in range(4 if role=='uniform' else 1):
            height[role,face]=bake(role,face)
    for actor,role in DESIGN['actors'].items():
        bindings.extend(register(actor,role,0,base_frames(),height[role,0]))
        if actor=='CaelumPortDefender':
            for face in range(4):
                bindings.extend(register(actor,role,face,{f'V9G{face}':dict(zip('ABCDEFGHIJKLMNOPQRST',GUARD_FRAMES+[33,14,34],strict=True))},height[role,face],True))
    write_software_falls()
    (SRC/'caelum/data/port_troops.modeldef').write_bytes(('\n\n'.join(bindings)+'\n').encode())


if __name__=='__main__':main()
