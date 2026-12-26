"""Author the Mikilo variant from the preserved #690 portrait and articulated blockout."""
from pathlib import Path
import hashlib
import json
import math
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "assets/source/art/duendes_690"
OUT = ROOT / "assets/source/art/mikilo_1153"
LAYERS = "iron fleece scale horn pelt quill russet gold jet bone poncho feltband".split()


def surfaces():
    """Local UV tiles for worn iron, loops of yarn, scutes, fur, plumage and loom work."""
    size = 256
    rng = np.random.default_rng(1153)
    y, x = np.mgrid[:size, :size] / size
    def noise(w, h):
        a = rng.normal(0, 1, (h, w)).astype('f')
        return np.asarray(Image.fromarray(a).resize((size, size), Image.Resampling.BICUBIC))
    def wave(phase):
        return np.cos(math.tau * phase)
    plates = []
    def plate(rgb, tone, tint=0):
        c = np.asarray(rgb)[None,None,:] * np.maximum(.08, tone[:,:,None])
        plates.append(np.clip(c + tint, 0, 255).astype('uint8'))
    grain = noise(242, 250)
    worn = noise(33, 25)
    broad = noise(5, 6)
    m = .82+.14*wave(x*2)+.055*grain+.11*worn+.072*broad+.038*noise(9,230)
    edge = (np.minimum(y,1-y)<.08)*.19
    plate([107,119,125], m+edge, np.maximum(0,broad-.85)[:,:,None]*[29,7,-9])
    strands = x*20+.06*noise(27,15)
    stitches = y*20+.34*wave(strands)+.06*noise(19,37)
    plate([208,176,124], .91+.11*grain+.11*wave(stitches)+.14*wave(strands)+.075*wave(stitches*3+strands)+.045*broad)
    rows = y*13+.03*noise(11,23)
    sc = rows+.2*wave(7*x+np.floor(rows)/2)
    plate([175,106,48], .82+.06*grain+.095*worn+.15*wave(sc)+.075*wave(7*x)+.14*wave(sc*2))
    plate([65,44,31], .8+.1*broad+.13*noise(112,6)+.08*grain+.45*y*y)
    for color, flow in [([81,54,40],.18),([33,74,75],.5),([152,67,30],.43)]:
        u=x+flow*(y-.5)**2+.018*noise(5,4)
        barb=.08*wave(u*66)+.06*wave(103*u+y)+.07*noise(176,7)
        plate(color, .82+.12*broad+.065*grain+barb+.06*noise(67,3)+.26*y)
    plate([255,165,26],1.14+.10*grain+.12*worn)
    plate([24,19,18], .86+.15*grain+.14*worn)
    plate([233,208,157], .91+.03*grain+.065*noise(12,22))
    thread=1+.065*wave(89*x)+.06*wave(77*y)+.09*grain+.05*worn+.055*broad
    border=(abs(y-.25)<.05)|(abs(y-.73)<.045)
    lozenge=abs((x*10)%1-.5)+abs(((y-.25)*11+.5)%1-.5)
    tex=np.where(border[:,:,None],np.where((lozenge<.32)[:,:,None],[216,161,84],[45,29,26]),[119,45,30])
    tex=np.where((np.abs((x*16)%1-.5)<.08)[:,:,None],tex*.79,tex)
    plate(tex[0,0],thread, (tex-tex[0,0])*thread[:,:,None])
    plate([41,29,24], 1+.17*grain+.085*worn+.13*broad)
    return Image.fromarray(np.vstack([np.hstack(plates[i:i+4]) for i in range(0,12,4)]))


def build():
    d=json.loads((SOURCE/'mikilo.json').read_bytes())
    d.update(issue=1153, status='regional_composite_for_author_review')
    for i,key in enumerate(LAYERS):
        d['materials'][key]=dict(tile=[i%4,i//4],native_batch='detail')
    shapes=[]
    def ball(part,name,mat,center,radii,n=12):
        shapes.append(dict(kind='ellipsoid',part=part,name=name,material=mat,center=center,radii=radii,segments=n,rings=max(5,n//2)))
    def tube(part,name,mat,rows,n=10):
        shapes.append(dict(kind='tube',part=part,name=name,material=mat,rows=rows,segments=n))
    for s in d['shapes']:
        name=s['name']
        side=s['part'].split('_')[0]
        if s['part'].endswith('_foot') or 'hairy calf' in name:continue
        if s['part'].endswith('_hand'):
            if 'nail' in name:continue
            s['material']='iron' if side=='right' else 'fleece'
            if 'radii' in s:s['radii']=[r*1.2 for r in s['radii']]
            if 'rows' in s:
                for r in s['rows']:
                    r[3]*=1.18;r[4]*=1.18
        if name=='short uneven shoulder cloth':
            s['material']='poncho'
            s['row_materials']=['poncho','border','feltband','poncho','poncho','border']
            s['uv_projection']=dict(axes=[1,2],bounds=[-20,38,20,64],flip_v=True,only_materials=['poncho'])
        if name in ('worn irregular felt brim','bent pointed felt crown'):
            s['material']='feltband'
            s.pop('uv_projection',None)
            s.pop('row_materials',None)
        if name=='pointed ear 1':
            s['material']='pelt'
            for v in s['outline']:v[2]+=.35*(v[1]-8)
        shapes.append(s)
    for side,sign in [('right',-1),('left',1)]:
        shin=side+'_shin';foot=side+'_foot'
        y=sign*8.05
        tube(shin,side+' scaly hock','scale',[[-.6,y,19,2.7,2.7],[-1,y,16,2.45,2.4],[-1.5,y,13.2,1.75,1.7],[-1,y,10,1.55,1.6],[.4,y,6.2,1.8,1.74],[.6,y,5.2,1.9,1.9]],16)
        for j in range(5):
            z=8+j*1.65
            ball(shin,side+' shin plate '+str(j),'scale',[.32+(z-11)**2*.036,y,z],[.62,1.57,.74])
        tube(shin,side+' spur','horn',[[-2,y,10,1.1,.99],[-3.9,y,10.8,.7,.65],[-5,y,12,.14,.1]])
        ball(foot,side+' ankle','scale',[.6,y,4.4],[2.8,2.37,2.9],16)
        for j,(x,dy) in enumerate([(10,-5.9),(13.6,0),(10,5.9),(-5,1.75*sign)]):
            label=side+' toe '+str(j)
            tube(foot,label,'scale',[[.7,y,4.2,1.5,1.62],[x*.35,y+dy*.38,2.65,1.4,1.32],[x*.65,y+dy*.75,1.62,1.18,1.12],[x*.82,y+dy*.9,1.51,1.23,1.25],[x,y+dy,1.44,.76,.78]])
            tube(foot,label+' hooked claw','horn',[[x*.86,y+dy*.92,1.65,.92,.86],[x,y+dy,1.66,.71,.72],[x*1.12,y+dy*1.12,1.27,.53,.52],[x*1.21,y+dy*1.2,.22,.07,.06]])
        part=side+'_fore'
        mat='iron' if sign<0 else 'fleece'
        tube(part,side+' gauntlet','iron' if sign<0 else 'fleece',[[2.3,sign*20.3,39,5.08,5.04],[2.4,sign*20.3,37,5.14,5.15],[3,sign*20.15,32,3.25,3.27],[3,sign*20.15,31,3.55,3.61]],20)
        for j,z in enumerate([38.8,36.6,32.8]):
            r=[5.34,5.17,3.97][j]
            tube(part,side+' cuff '+str(j),mat if j!=1 else 'leather',[[2.6,sign*20.25,z+.5,r,r],[2.6,sign*20.25,z-.55,r,r]],20)
        if sign<0:
            for j in range(4):
                ball(part,'rivet '+str(j),'ochre',[6.8-.39*(j-1.5)**2,-20+(j-1.5)*1.95,36.65],[.66,.67,.7])
                ball(side+'_hand','knuckle '+str(j),'iron',[5.12-.28*(j-1.5)**2,-20.4+(j-1.5)*2.12,27.35],[1.45,1.31,1.48])
        else:
            for j in range(14):
                a=math.tau*j/14
                ball(part,'tuft '+str(j),'fleece',[2.4+4.74*math.cos(a),20.3+4.74*math.sin(a),39+.26*math.sin(3*a)],[1.1,1.1,1.3],8)

    # One side retains the earlier projected portrait. The other has a real muzzle,
    # brow, ruff, nose pad, projecting eye and a curled lip.
    ball('head','canine cheek','pelt',[5.3,4.5,73.3],[4.56,4.2,7.23],22)
    for j in range(6):
        y=2.2+j*1.18
        tube('head','ruff '+str(j),'pelt',[[4.7,y,76,1.7,2.8],[6,y+1,72,1.6,2.35],[5.3,y+2.9,67+j*.27,1.2,1.33],[4.1,y+3.8,64.5+j*.5,.12,.11]])
    tube('head','canine snout','pelt',[[6.2,3.4,73.2,3.5,3.2],[10,3.1,73,3.4,2.74],[13,2.8,72.4,2.9,2.2],[15.5,2.55,72.5,2.16,1.67]],20)
    ball('head','nose pad','jet',[15.4,2.6,73],[1.69,2.45,1.47],18)
    tube('head','jaw','pelt',[[6,3.45,68.9,3.3,2.35],[9,3.3,68.7,2.84,1.75],[12.6,2.9,69,2.19,1.28],[14.65,2.6,69.75,1.7,.94]],16)
    tube('head','snarl','jet',[[8.3,5.9,70.45,.63,.64],[11.25,3.75,70,2.9,.92],[14.6,2.8,70.5,1.88,.66]])
    for j in range(3):
        x=12.8-j*1.61;y=5.01+.58*j
        tube('head','canine tooth '+str(j),'bone',[[x,y,71.4,.62,.7],[x-.1,y,70.2,.43,.44],[x-.62,y-.05,68.65+.52*j,.06,.06]])
    for side,sign in [('human',-1),('hound',1)]:
        x=7.9 if sign<0 else 9.24
        y=4.65*sign;z=77.5
        ball('head',side+' socket','jet',[x-.28,y,z],[1,2.05,1.48],16)
        ball('head',side+' eye','gold',[x+.1,y,z],[1,1.65,1.12],20)
        ball('head',side+' pupil','jet',[x+1.03,y-.17*sign,z],[.27,.44,.79],12)
        ball('head',side+' glint','bone',[x+1.28,y-.36,z+.47],[.1,.22,.19],8)
        tube('head',side+' brow','pelt',[[x-.8,sign*1.35,77.5,.63,.74],[x+.37,sign*3.7,78.49,1.04,.86],[x-.45,sign*6.1,79.45,.86,.93],[x-2.7,sign*8,79.46,.44,.43]])
    # A fan of curved, overlapping feathers rooted at the sacrum. The shaft
    # stays above ground and each vane narrows at the free end.
    d['parts']['tail']=dict(parent='pelvis',pivot=[-6,0,40])
    for action,clip in d['motion'].items():
        clip['transforms']['tail']=[dict(kind='rotate',axis='z',phase=.8,amplitude=4 if action=='idle' else 10)]
    ball('tail','tail root','pelt',[-8,0,40],[6.1,5.35,5.21],16)
    for j in range(-5,6):
        outer=j%2==0
        length=44-abs(j)*3.5-(0 if outer else 6)
        rows=[];shafts=[]
        for i,width in enumerate([.35,1.18,2.24,2.61,2.66,2.39,2.04,1.42,.13]):
            t=i/8
            x=-7-length*t
            y=j*(.65+3.5*t)+3*math.sin(t*2.6)
            z=40+20*math.sin(t*math.pi*.92)-23*t*t-(3.8 if not outer else 0)*t-abs(j)*t*1.7
            rows.append([x,y,z,width,.15+.12*width])
            shafts.append([x,y,z+.14+.12*width,.18-.12*t,.18-.12*t])
        tube('tail','vane '+str(j),'quill' if outer else 'russet',rows,8)
        tube('tail','shaft '+str(j),'ochre' if not outer else 'pelt',shafts,6)
    d['shapes']=shapes
    return d


if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    path=OUT/'mikilo.json'
    path.write_bytes((json.dumps(build(),ensure_ascii=False,indent=2)+'\n').encode())
    texture=OUT/'mikilo-plumage.png'
    surfaces().save(texture,compress_level=9)
    sheet=SOURCE/'ANIMATION.json'
    data=json.loads(sheet.read_bytes())
    item=data['species']['mikilo']
    item['design']=path.relative_to(ROOT).as_posix()
    item['textures']['detail']=texture.relative_to(ROOT).as_posix()
    for source in (Path(__file__).resolve(),SOURCE/'mikilo.json',texture):
        data['source_sha256'][source.relative_to(ROOT).as_posix()]=hashlib.sha256(source.read_bytes()).hexdigest()
    sheet.write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode())
