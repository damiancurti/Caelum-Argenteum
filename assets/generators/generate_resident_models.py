"""Build the mansion cast from the modular sculpts, with their own regalia and native pose banks."""
from functools import lru_cache
import json
from math import cos, exp, pi, sin
import re
import numpy as np
from PIL import ImageColor
from scipy.spatial import cKDTree

from character_mesh_frames import ROOT, Surface, encode, read_model
from sculpted_character_art import Sculpt, inset_eye, paint, surfaces
from generate_player_action_motion import pose, turn
from generate_prisoner_sprites import SOURCE_PREFIXES
from shoulder_strap import strap_sections

SRC = ROOT / 'src'
OUT = SRC / 'models/caelum/residents'
PLAYERS = SRC / 'models/caelum/players'
ROWS = json.loads((ROOT / 'assets/source/art/resident_models/wardrobes.json').read_bytes())['actors']
# Nods, recoils, a shrug, a bowed head and a hand to the chin give Palomo's
# six authored dialogue reactions different silhouettes from across the room.
EXPRESSIONS = {
    'PLLF': (16,44,13,24,43,16,-7,4,9),
    'PLAG': (26,62,24,47,26,8,8,-4,-13),
    'PLJY': (65,19,-12,71,22,-16,-5,6,12),
    'PLSP': (40,58,-19,52,63,-21,-12,0,18),
    'PLSD': (4,8,10,8,13,9,15,4,-25),
    'PLTH': (8,55,18,38,106,52,4,-7,-13),
}


@lru_cache(maxsize=60)
def player(stem):
    return read_model((PLAYERS / (stem+'.md3')).read_bytes())


class Attachment:
    def __init__(self, stem):
        self.source = np.concatenate([s.positions for s in player(stem)], axis=1)
        self.tree = cKDTree(self.source[0])

    def fit(self, points):
        ds, ids = self.tree.query(points, k=8)
        w = 1/np.maximum(ds,.3)**2
        w /= w.sum(axis=1,keepdims=True)
        return points[None] + np.einsum('fvkc,vk->fvc',self.source[:,ids]-self.source[0,ids],w)

    def rigid(self, points):
        neutral = self.source[0]
        mean = neutral.mean(axis=0)
        result=[]
        for frame in self.source:
            u, _, vt = np.linalg.svd((neutral-mean).T @ (frame-frame.mean(axis=0)))
            if np.linalg.det(u@vt)<0: u[:,-1]*=-1
            result.append((points-mean)@u@vt+frame.mean(axis=0))
        return np.array(result)


def pigeon(m):
    ring=[(137,0,4.4,4.7),(145,0,6.8,6.5),(151,1,8.2,8.1),
          (156,1,9.2,9),(161,1,9.6,9.1),(165,0,8.4,8.6),(169,-1,5.7,6.4),(170,-1,2.4,3.4)]
    def facial(a,z):
        cx,rx,ry=[np.interp(z,[p[0] for p in ring],[p[i] for p in ring]) for i in (1,2,3)]
        recess=1.6*exp(-((abs(a)-.88)/.27)**4-((z-161)/1.9)**4)
        return np.array((cx+(rx-recess)*cos(a),(ry-recess)*sin(a),z))
    angles=np.linspace(-pi,pi,100,endpoint=False)
    m.rings('head','skin',[[facial(a,z) for a in angles] for z in np.unique([*np.arange(157,165,.5),*[p[0] for p in ring]])])
    for side in (-1,1):
        def rim(u,v):
            a=side*(.88+u*.235)
            return facial(a,161+v*1.58)
        def lens(u,v):
            a=side*(.88+u*.235)
            return rim(u,v)+np.array((cos(a),sin(a),0))*.18
        inset_eye(m,lens,rim,np.array((.64,.77*side,0)),'cheek','iris','brass')
        m.patch('head','furshade',[(7,4*side,150),(-1,7*side,154),(-3,6*side,145),(1,5*side,140)],(4,6.5*side,148))
    m.sweep('head','nose',[(8,0,158,3.7,2.4),(13,0,157,3.3,2.1),(17,0,154.7,.4,.54)])
    m.sweep('head','horn',[(8,0,155.8,2.8,1.4),(12,0,155.3,2.2,.8),(16.8,0,154.65,.24,.22)])
    m.loft('head','dark',[(165,0,0,13,14),(166,0,0,15.2,14.8),(167,0,0,14.7,14.2)],26)
    m.loft('head','dark',[(166,0,0,9.1,10),(169,0,0,9.5,10.5),(182,-.7,0,10.4,11),(183,-.7,0,9.9,10.8)],24)
    m.loft('head','seam',[(167,0,0,9.7,10.7),(170.3,0,0,9.9,10.95)],24)


def messenger_bag(m):
    # Both ends run into the leather gussets. Palomo wears the bag on his
    # left, so the strap travels over his right shoulder and across the back.
    route = [
        (12,16,95,1,.6,0),(12.8,14,100,1,.4,0),(14,9,107,1,.2,0),
        (15.9,4,114,1,0,0),(17.4,-3,121,1,0,0),(16.4,-9,128,1,-.15,0),
        (14.2,-13,133,1,-.2,.45),(8.6,-14,136,1,-.2,1),
        (4.3,-15,138.75,.5,-.25,1),(0,-15.4,139.8,0,-.25,1),
        (-5.2,-15,139.4,-.6,-.25,1),(-10.2,-14,136,-1,-.25,.65),
        (-13.6,-11,131,-1,-.3,.1),(-14.8,-6,126,-1,0,0),
        (-13.1,-1,120,-1,0,0),(-11.1,5,113,-1,.2,0),
        (-10.2,11,106,-1,.4,0),(-8.8,16,101,-.7,1,0),
        (-5.2,19,98,-.35,1,0),(0,21.3,96,0,1,0),(4,22,94,0,1,0)
    ]
    m.rings('torso','leather',strap_sections(route,4.7,1.6))
    m.loft('torso','leather',[(81,6.6,20,5,4.8),(83,6.6,20,7.2,6.5),
                               (95,6.6,20,7.2,6.5),(97,6.6,20,6,5.7)],16,.43)
    m.loft('torso','seam',[(90,6.6,20,7.6,6.9),(96,6.6,20,7.5,6.9),
                            (97,6.6,20,6.1,6.1)],16,.42)
    m.oval('torso','brass',(14.3,20,91),(1,1.6,1.6))
    m.oval('torso','brass',(17.2,-9,128),(.75,1.15,1.15))


def wardrobe(template):
    m=Sculpt()
    bear=template=='Rulo'
    width=1.14 if bear else 1
    def collar(mat,z,rx,ry,h):
        m.loft('torso',mat,[(z,0,0,rx,ry*width),(z+h,0,0,rx*.93,ry*width*.95)],20)
    def cloth(mat,outline,peak):
        m.patch('torso',mat,outline,peak)
    if template=='Palomo': pigeon(m)
    if bear:
        for side in (-1,1):
            for j in range(3):
                m.oval('sleeve','metal' if j==0 else 'seam',(0,side*(20+2*j),134-j*3),(12-j*.7,10-j*.6,7.6-j*.75))
                m.oval('sleeve','brass',(9-j,side*(22+2*j),134-j*3),(1.15,1.15,1.2))
        for z in (125,117,109):
            collar('metal',z,17+(z-110)*.07,19.4,6)
        cloth('sash',[(13,-9,94),(13,9,94),(12,7,64),(13,0,59),(12,-7,64)],(16,0,80))
    else:
        # Split coat tails keep the legs clear during the seated and walking poses.
        for side in (-1,1):
            cloth('cloth',[(10,side*15,109),(-9,side*16,109),(-12,side*19,62),
                  (0,side*22,57),(10,side*18,70)],(0,side*19,84))
            cloth('seam',[(-8,side,105),(-9,side*16,109),(-13,side*19,62),
                  (-14,side*3,58)],(-15,side*10,78))
        if template=='Caella':
            m.loft('torso','cloth',[(116,0,0,19,30),(123,0,0,19,29),(134,-1,0,14,23),(143,-1,0,8,10)],26)
            collar('trim',115.8,19.4,30.3,1.4)
            m.oval('torso','brass',(11,0,137),(2.1,2.2,2.5))
            cloth('trim',[(13,-9,91),(13,9,91),(11,13,63),(11,-13,63)],(15,0,75))
        elif template=='Argento':
            collar('trim',135,15,19,6)
            cloth('trim',[(12,-7,130),(12,7,130),(15,8,65),(15,-8,65)],(18,0,99))
            for z in (73,88,109):
                cloth('brass',[(17,-3,z),(17,0,z+5),(17,3,z),(17,0,z-4)],(18.7,0,z))
        else:
            for side in (-1,1):
                cloth('sash' if template=='Palomo' else 'seam',
                      [(9,side*10,138),(14,side*17,131),(14,side*9,122),(16,side*2,109)],
                      (16,side*10,125))
            for z in (102,111,120):
                m.oval('torso','brass',(15.7,1,z),(1.1,.9,.9))
            if template=='Palomo':
                messenger_bag(m)
                m.oval('torso','metal',(12,12,133),(1.6,3,3))
    return m


def extended(surface, part, dialogue):
    base=surface.positions
    # The intermediate impact and settle are distinct frames on the articulated fall.
    extra=[(base[13]+base[14])*.5,(base[14]+base[15])*.5]
    if dialogue:
        for params in EXPRESSIONS.values():
            for intensity in (.26,.73,1,.48):
                points=pose(base[0],part,[x*intensity for x in params[:8]])
                if part.startswith('head'):
                    points=turn(points,(0,0,140),params[8]*intensity,'pitch')
                extra.append(points)
    return Surface(np.concatenate((base,np.asarray(extra))),surface.faces,surface.uv,surface.shader)


def build(row):
    name,template,identity,face,hair,weapon,prefix,*colors=row
    body='b'+str(identity)
    shader='models/caelum/residents/'+name.lower()+'.png'
    meshes=[]
    def attach(raw,part):
        for s in raw:
            s=Surface(s.positions,s.faces,s.uv,shader)
            meshes.append(extended(s,part,template=='Palomo'))
    for slot in ('shirt','trousers','boots','belt','hands'):
        attach(player(body+'_'+slot),body+'_'+slot)
    if template!='Palomo':
        attach(player(f'head{identity}_{face}'),'head')
        if hair is not None: attach(player(f'hair{identity}_{hair}'),'hair')
    skull=Attachment(f'head{identity}_{face}')
    torso=Attachment(body+'_shirt')
    outfit=wardrobe(template)
    for joint in ('head','torso','sleeve'):
        parts=[piece for piece in outfit.parts if piece.joint==joint]
        if not parts: continue
        transform=skull.rigid if joint=='head' else torso.fit
        attach(surfaces(parts,shader,lambda piece:transform(piece.vertices)),
               'head' if joint=='head' else ('a1_coat' if joint=='sleeve' else 'coat'))
    skin,haircolor,coat,sash,trim,pants=map(ImageColor.getrgb,colors)
    def shade(rgb,k):return tuple(min(255,round(n*k)) for n in rgb)
    palette=dict(skin=skin,cheek=shade(skin,.84),ear=shade(skin,.87),lip=shade(skin,.72),
                 hair=haircolor,hairlight=shade(haircolor,1.19),brow=shade(haircolor,.73),
                 cloth=coat,seam=shade(coat,.78),sash=sash,pants=pants,trim=trim,
                 metal=trim if template=='Rulo' else (160,162,157),fur=skin,
                 furshade=shade(skin,.69),furcream=shade(skin,1.28))
    if template=='Palomo':palette.update(iris=(216,153,51),nose=(54,54,50),horn=(119,110,91),dark=(36,35,39))
    filename=name.lower()
    (OUT/(filename+'.png')).write_bytes(paint(palette))
    (OUT/(filename+'.md3')).write_bytes(encode(filename,meshes))


def states(row):
    name,template,*_,prefix=row[:7]
    idle,walk,fight,rest=prefix.split()
    bindings={}
    def bind(sprite,letters,frames):
        bindings.update({(sprite,c):f for c,f in zip(letters,frames,strict=True)})
    bind(idle,'AB',[0,1]);bind(walk,'AB' if template=='Palomo' else 'ABCD',[2,3] if template=='Palomo' else [4,5,29,30])
    if template=='Palomo':
        bind('PARN','ABCD',[4,5,29,30]);bind(rest,'AB',[16,17]);bind(fight,'AD',[11,1])
        bind('PLDF','ABCD',[12,13,33,14])
        for i,s in enumerate(EXPRESSIONS):bind(s,'ABCD',range(35+4*i,39+4*i))
    else:
        bind(fight,'ACDEFGHIJKL',[0,9,31,10,11,12,13,33,14,34,15])
        bind(rest,'ABCDEFG',[16,17,6,7,8,7,8])
        bind(SOURCE_PREFIXES[template.lower()]['combat'],'E',[10])
    return bindings


def register(row, cls):
    name,template,identity,face,hair,weapon=row[:6]
    filename=name.lower()
    # Preserve the actor's physical dimensions and its existing map-specific sprite scale.
    physical=SRC/'caelum/actors'/('CaelumFolkloreCharacters.zs' if template=='Palomo' else 'Caelum'+template+'.zs')
    defaults=physical.read_text('utf8').split('class Caelum'+template+' :',1)[1].split('Default',1)[1]
    height=float(re.search(r'Height ([.\d]+);',defaults)[1])
    actor_scale=float(re.search(r'Scale ([.\d]+);',defaults)[1])
    top=max(s.positions[0,:,2].max() for s in read_model((OUT/(filename+'.md3')).read_bytes()))
    scale=height/(top*actor_scale)
    lines=[f'Model {cls}','{','    Path "models/caelum/residents"',f'    Model 0 "{filename}.md3"',
           f'    Skin 0 "{filename}.png"',f'    Scale {scale:.6f} {scale:.6f} {scale:.6f}',
           '    CorrectPixelStretch','    DontCullBackFaces']
    if weapon is not None:
        lines+=['    Path "models/caelum/players/gear"',f'    Model 1 "w{weapon}_1.md3"',f'    Skin 1 "w{weapon}_1.png"']
    for (sprite,letter),frame in states(row).items():
        lines.append(f'    FrameIndex {sprite} {letter} 0 {frame}')
        if weapon is not None:
            held=frame if frame<12 or frame in (29,30,31,32) else -1
            lines.append(f'    FrameIndex {sprite} {letter} 1 {held}')
    return '\n'.join([*lines,'}'])


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    blocks=[]
    for row in ROWS:
        name,template=row[:2]
        build(row)
        classes=['Caelum'+name]
        if name==template:
            classes.append('CaelumStandalonePlayer')
            if name!='Palomo':classes.append('CaelumPassive'+name)
        if name=='Argento':classes.extend(('CaelumDiagnosticNonExplosiveShooter','CaelumDiagnosticExplosiveShooter'))
        if name=='Ronnie':classes.append('CaelumScheduledWorker')
        if name=='Palomo':classes.append('CaelumHuntPalomo')
        for cls in classes:blocks.append(register(row,cls))
        print(name,flush=True)
    (SRC/'caelum/data/resident_models.modeldef').write_bytes(('\n\n'.join(blocks)+'\n').encode())


if __name__=='__main__':
    main()
