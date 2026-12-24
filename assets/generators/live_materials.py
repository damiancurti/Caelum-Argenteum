"""#1126. Bind authored Zupay, wardrobe and apparition materials to actual poses."""
from collections import defaultdict
from pathlib import Path
import json
from hashlib import sha256
import re
import struct
import numpy as np
import cast_materials as c
import sys
sys.path.append(str(c.ROOT/"assets/validation_v5_18_27"))
from tailoring import cloth_mesh
from character_mesh_frames import Surface, encode, read_model

M=c.MODELS
S=c.SRC
SH=S/'shaders/caelum'
OUT=M/'cast'
D=S/'caelum/data'
emit=c.emit
spec=json.loads(Path(__file__).with_name('live_materials.json').read_bytes())


def zupay():
    c.demon_surfaces(spec['portrait'],True)
    face=(SH/'cast_copper.fp').read_text('utf8')
    for a,b in [('.0295-abs','.033-abs'),('.89826','.8897'),('5.78','5.34'),('7.55','7.62'),
                ('face.y+=.024','face.y+=.037'),('clamp(face,.01,.99)*vec2(.5,1.)','vec2(.5,0.)+clamp(face,.01,.99)*vec2(.5,1.)')]:
        assert a in face
        face=face.replace(a,b)
    emit(SH/'cast_king.fp',face)
    emit(SH/'cast_king_hands.fp','#define TYPE_KING 1\n'+(SH/'cast_hands.fp').read_text('utf8'))


def wardrobes():
    # Align the low-cost MD3 path with the reference poses used by IQM.
    registry=(S/'caelum/character/CaelumAppearanceRegistry.zs').read_text('utf8')
    heights=[int(n) for n in re.search(r'heights\[\] = \{([^}]+)',registry)[1].split(',')][::2]
    tally=defaultdict(int)
    for neutral in sorted((M/'players').glob('b*_*.md3')):
        match=re.fullmatch(r'b(\d+)_(shirt|belt|trousers|gloves|boots)',neutral.stem)
        if not match:continue
        i=int(match[1])
        fitted=read_model(cloth_mesh(neutral.read_bytes(),4,heights[i])[0])
        for p in [neutral]+sorted((M/'held/players').glob('*/'+neutral.name)):
            raw=bytearray(p.read_bytes())
            pos=struct.unpack_from('<I',raw,100)[0]
            for a,b in zip(read_model(raw),fitted,strict=True):
                assert np.array_equal(a.faces,b.faces) and len(a.uv)==len(b.uv)
                start,end=struct.unpack_from('<I4xI',raw,pos+96)
                raw[pos+start:pos+start+8*len(b.uv)]=b.uv.astype('<f4').tobytes()
                pos+=end
            emit(M/'rig/idle'/p.relative_to(M),bytes(raw))
            tally[i]+=1
    assert len(tally)==len(heights) and min(tally.values())>=5
    for style in ('shirt','rustic'):
        shirt=(SH/('cloth_'+style+'.fp')).read_text('utf8')
        # Sample the weave as a secondary colour texture, never as emission.
        matte=shirt.replace('brighttexture','weaveTex').replace('*sheen*rim','*.12*sheen*rim')
        matte=matte.replace('1.65*gather*folds','1.28*gather*folds').replace('.56*amount*grain','.75*amount*grain')
        emit(SH/('matte_'+style+'.fp'),matte)
    original=(D/'player_cloth.gldefs').read_text('utf8')
    emit(D/'matte_cloth.gldefs',original.replace('brightmap ','texture weaveTex ').replace('caelum/cloth_','caelum/matte_'))


def tongues(surfaces,shader):
    # Tapered tongues rooted on authored vertices follow the spine, ears and tail.
    pts=[];faces=[];coords=[]
    for j,(x,y,z,width,height) in enumerate(spec['fire_roots']):
        s=min(surfaces[2:],key=lambda a:np.min(np.linalg.norm(a.positions[0]-[x,y,z],axis=1)))
        anchor=np.argmin(np.linalg.norm(s.positions[0]-[x,y,z],axis=1))
        root=s.positions[:,anchor].astype(float)
        base=len(pts)
        for k in range(8):
            a=k/7
            r=width*(1-a)**.72*(.85+.23*np.sin(6*a))
            for t in range(9):
                theta=t*np.pi/4
                pts.append(root+np.array([r*np.cos(theta)-height*.28*a**2+width*.5*np.sin(j+7*a)*a,
                    r*.76*np.sin(theta)+width*.55*np.sin(j+5*a)*a,height*(a-.13)]))
                coords.append([t/8,a])
                if t<8 and k<7:
                    v=base+9*k+t
                    faces.extend([(v,v+1,v+9),(v+9,v+1,v+10)])
    return Surface(np.stack(pts,axis=1),np.array(faces),np.array(coords),shader)


def apparitions():
    path=M/'folklore/apparitions'
    eye=c.skin('ember',path/'iris.png','ember')
    flame=c.skin('blaze',path/'iris.png','blaze')
    pale=c.skin('wisp',M/'folklore/distinctforms/materials.png','wisp')
    for name,folder in [('mulanima','apparitions'),('luzmala','distinctforms')]:
        for base in ['folklore/'+folder,'enemy_attacks']:
            pieces=c.model(base+'/'+name)
            frames=len(pieces[0].positions)
            if name=='mulanima':
                iris=pieces[0]
                center=iris.positions.mean(axis=1,keepdims=True)
                delta=iris.positions-center
                iris.positions=center+delta*np.array([1.24,1.02,1.19])
                iris.shader=eye
                pieces.append(tongues(pieces,flame))
            else:
                for s in pieces:s.shader=pale
            title=name+('_attack' if base=='enemy_attacks' else '')
            output=encode(title,pieces)
            assert all(len(s.positions)==frames for s in read_model(output))
            emit(OUT/(title+'.md3'),output)


def bind():
    seen=set()
    lights=defaultdict(set)
    for group in ['native_creatures','zupay_slam','apparition_combat','distinct_form_combat','enemy_attacks','painted_figures']:
        file=D/(group+'.modeldef')
        old=file.read_text('utf8')
        def modify(m):
            cls,body=m.groups()
            model=re.search(r'Model 0 "(\w+)\.md3"',body)
            if not model:return m[0]
            stem=model[1]
            if cls=='CaelumZupayColossus':
                seen.add(stem)
            elif cls in ('CaelumBestiary027','CaelumBestiary029') and stem in ('mulanima','luzmala','mulanima_attack','luzmala_attack'):
                if 'models/caelum/enemy_attacks' in body:
                    body=body.replace(stem+'.md3',stem+'_attack.md3')
                    stem+='_attack'
                for sprite,frame in re.findall(r'FrameIndex (\w+) (\w+) 0 ',body):
                    if sprite not in spec['death_sprites']:lights[cls].add(sprite+frame)
            else:return m[0]
            assert (OUT/(stem+'.md3')).exists()
            body=re.sub('Path "models/caelum/[^"]+"','Path "models/caelum/cast"',body,count=1)
            body=re.sub('    Skin 0 "[^"]+"\\n','',body)
            return 'Model '+cls+body
        new=re.sub(r'^Model (\w+)(\s*\{[^}]*\})',modify,old,flags=re.M)
        if new!=old:
            if c.CHECK:raise ValueError(file)
            file.write_bytes(new.encode())
    assert seen==set(c.DESIGN['zupay'][2].split()+['slam'])
    assert len(lights)==2
    for key in sorted(lights):
        style=spec['illumination'][key]
        light=style['name']
        c.defs.append(style['definition'])
        c.defs.extend(['object '+key,'{'])
        c.defs.extend('    frame '+f+' { light '+light+' }' for f in sorted(lights[key]))
        c.defs.append('}')
    emit(D/'live_materials.gldefs','\n'.join(c.defs))



def export_records():
    # Keep original model digests alongside the live replacements. Only these
    # two definitions move to cast/, with their existing sprite mappings.
    source=c.ROOT/'assets/source/art'
    gallery=source/'regional_gallery_825/PROVENANCE.json'
    provenance=json.loads(gallery.read_bytes())
    for folder,group,stem in [('apparitions_797','apparition_combat','mulanima'),
                              ('distinct_forms_822','distinct_form_combat','luzmala')]:
        path=source/folder/'EXPORT.json'
        report=json.loads(path.read_bytes())
        for resource in [D/(group+'.modeldef'),OUT/(stem+'.md3'),OUT/(stem+'_attack.md3')]:
            report['sha256'][resource.relative_to(S).as_posix()]=sha256(resource.read_bytes()).hexdigest()
        emit(path,json.dumps(report,indent=2))
        key=path.relative_to(c.ROOT).as_posix()
        if key in provenance['reused_source_sha256']:
            provenance['reused_source_sha256'][key]=c.data[key]
    emit(gallery,json.dumps(provenance,indent=2))


if __name__=='__main__':
    zupay()
    wardrobes()
    apparitions()
    bind()
    export_records()
    print('Verified' if c.CHECK else 'Generated',len(c.data),'live assets')
