"""Build a local silent exhibit from the current standalone release's actual animal assets."""
from pathlib import Path
import io
import json
import os
import re
import struct
import zipfile
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(os.environ.get('CAELUM_FAUNARIUM_DIR', ROOT / 'build/galeria-caballo-toro')).resolve()
ANIMALS = [
    ('Carpincho', 'CaelumWildCapybara', 'ACPY', 'ABCD', 'caelum/data/atlas_wildlife.modeldef', 1),
    ('Ñandú', 'CaelumWildRhea', 'ARHE', 'ABCD', 'caelum/data/atlas_wildlife.modeldef', 1),
    ('Guanaco', 'CaelumWildGuanaco', 'AGUA', 'ABCD', 'caelum/data/atlas_wildlife.modeldef', 1),
    ('Toro', 'CaelumBullModelBody', 'B300', 'ABCDEFGHIJKLMNOPQRST', 'MODELDEF', 1),
    ('Rata gigante', 'CaelumGiantRat', 'RJAW', 'ABCD', 'caelum/data/native_creatures.modeldef', .11),
    ('Caballo de montar', 'CaelumRidingHorse', 'CHRS', 'ABCD', 'caelum/data/transport_vehicles.modeldef', .4),
]
NATIVE=json.loads((ROOT/'assets/campaign/ATLAS_NATIVE_FAUNA.json').read_bytes())['species']
DOMESTIC=json.loads((ROOT/'assets/validation_domestic_fauna/framing.json').read_bytes())
ANIMALS.extend((info['spanish'],'CaelumWild'+kind,info['sprite'],'ABCDEFGHIJKL',
                'caelum/data/native_wildlife.modeldef',1) for kind,info in NATIVE.items())
# Each row gives head and body X/Z/distance in the model's rendered map units.
FRAMING={
    1:(25,21,26,0,17,77),2:(18,54,15,0,28,101),3:(22,57,24,0,33,115),
    4:(41,29,38,0,27,140),5:(10,5.7,10,0,5,39),6:(31,53,27,0,32,111),
    7:(25.5,39,29,0,22,100),8:(27,8,31,-4,8,122),9:(3.7,4.8,7.0,0,3,16),
    10:(24,28,21,0,18,98),11:(24,30,22,0,19,99),12:(13,16,15,0,12,132),
}
PEDESTALS={9}
for row in DOMESTIC:
    prefix=next((name for key,name in (('Dog','Perro '),('Cat','Gato '),('Pigeon','Paloma ')) if row['key'].startswith(key)),'')
    ANIMALS.append(((prefix+row['name']).capitalize(),'CaelumDomestic'+row['key'],row['sprite'],'ABCDEFGHIJKL',
                    'caelum/data/domestic_fauna.modeldef',1))
    FRAMING[len(ANIMALS)]=row['framing']
    if row['pedestal']:
        PEDESTALS.add(len(ANIMALS))
COUNT=len(ANIMALS)
WIDTH=160*COUNT
FIRST_X=(160-WIDTH)//2
OVERVIEW=round(WIDTH*.62)

def make_wad(text):
    records = [(b'FAUNARIO', b''), (b'TEXTMAP', text.encode('ascii')), (b'ENDMAP', b'')]
    payload = bytearray()
    directory = bytearray()
    for name, data in records:
        directory.extend(struct.pack('<ii8s', 12 + len(payload), len(data), name))
        payload.extend(data)
    return struct.pack('<4sii', b'PWAD', len(records), 12+len(payload)) + payload + directory

def room():
    left=-WIDTH//2
    vertices=[(left,-OVERVIEW-250),(left,90),*((left+i*160,90) for i in range(1,COUNT+1)),(-left,-OVERVIEW-250)]
    entries = ['namespace="ZDoom";']
    for x,y in vertices:
        entries.append(f'vertex {{ x={x}; y={y}; }}')
    entries.append('sector { heightfloor=0; heightceiling=160; texturefloor="FLAPISO"; textureceiling="FLATECH"; lightlevel=226; }')
    for i in range(len(vertices)):
        texture=f'FAUNW{i}' if 1 <= i <= COUNT else 'FLAPARED'
        entries.append(f'sidedef {{ sector=0; texturemiddle="{texture}"; }}')
        entries.append(f'linedef {{ v1={i}; v2={(i+1)%len(vertices)}; sidefront={i}; blocking=true; }}')
    for i,x in enumerate(range(FIRST_X,WIDTH//2,160)):
        entries.append(f'thing {{ x={x}; y=0; angle=330; height={48 if i==11 else 0}; type={26101+i}; id={301+i}; skill1=true; skill2=true; skill3=true; skill4=true; skill5=true; single=true; coop=true; dm=true; }}')
    entries.append(('thing { x=0; y=-OVERVIEW; angle=90; type=1; skill1=true; skill2=true; skill3=true; skill4=true; skill5=true; single=true; coop=true; dm=true; }').replace('OVERVIEW',str(OVERVIEW)))
    for number,animal in enumerate(sorted(PEDESTALS)):
        hx=FIRST_X+(animal-1)*160
        base_vertex=len(vertices)+4*number
        base_side=len(vertices)+8*number
        entries.append('sector { heightfloor=36; heightceiling=160; texturefloor="FLAPARED"; textureceiling="FLATECH"; lightlevel=226; }')
        width=6 if animal==9 else 12
        for dx,dy in [(-width,-5),(-width,5),(width,5),(width,-5)]:
            entries.append(f'vertex {{ x={hx+dx}; y={dy}; }}')
        for j in range(4):
            entries.extend([f'sidedef {{ sector={number+1}; }}','sidedef { sector=0; texturebottom="FLAPARED"; }',
                            f'linedef {{ v1={base_vertex+j}; v2={base_vertex+(j+1)%4}; sidefront={base_side+2*j}; sideback={base_side+2*j+1}; twosided=true; }}'])
    return make_wad('\n'.join(entries))

def label(base, number, name):
    wall=Image.new('RGB',(160,160))
    for y in range(0,160,base.height):
        for x in range(0,160,base.width):
            wall.paste(base,(x,y))
    d=ImageDraw.Draw(wall)
    font=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',14)
    caption=f'{number}   {name}'
    if d.textlength(caption,font=font)>146:
        font=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',11)
    width=int(d.textlength(caption,font=font))
    left=(160-width)//2
    d.rounded_rectangle((left-7,35,left+width+7,59),3,fill=(39,38,29),outline=(195,177,128))
    d.text((80,46),caption,fill=(255,242,205),font=font,anchor='mm')
    out=io.BytesIO()
    wall.save(out,format='PNG')
    return out.getvalue()

def build(game_path, domestic_sprites=False):
    OUT.mkdir(exist_ok=True,parents=True)
    script=['version "4.14.2"']
    models=[]
    with zipfile.ZipFile(game_path) as game, zipfile.ZipFile(OUT/'faunario.pk3','w',compression=zipfile.ZIP_DEFLATED) as dst:
        def put(path, data):
            member=zipfile.ZipInfo(path,(1980,1,1,0,0,0))
            member.compress_type=zipfile.ZIP_DEFLATED
            dst.writestr(member,data)
        for name,color in [('FLAPISO',(100,92,76)),('FLATECH',(167,163,143)),('FLAPARED',(150,147,132))]:
            tile=Image.new('RGB',(80,80),color)
            brush=ImageDraw.Draw(tile)
            brush.line([(0,79),(79,79),(79,0)],fill=tuple(c-18 for c in color),width=1)
            encoded=io.BytesIO()
            tile.save(encoded,format='PNG')
            put('textures/'+name+'.png',encoded.getvalue())
        base=tile
        for i,(name,source,sprite,frames,binding,scale) in enumerate(ANIMALS,1):
            kind=f'FaunaReviewAnimal{i}'
            blocks=re.findall(r'(?mi)^Model\s+'+source+r'\s*\{[^}]+\}',game.read(binding).decode('utf8'))
            def supports(block,bank,letter):
                return bool(re.search(r'(?im)^\s*FrameIndex\s+'+bank+r'\s+'+letter+r'\s+',block))
            if sprite=='RJAW' and not any(supports(block,sprite,'A') for block in blocks):
                sprite,frames='RATG','A'
            block=next((block for block in blocks if supports(block,sprite,'A')),None)
            if not block:
                raise ValueError(f'Missing model for {source} in {game_path}')
            frames=''.join(letter for letter in frames if supports(block,sprite,letter))
            open_letter='K' if sprite=='B300' else 'C' if 'C' in frames else 'A'
            if not domestic_sprites or i<=COUNT-len(DOMESTIC):
                models.append(re.sub(r'Model\s+'+source,'Model '+kind,block,count=1,flags=re.I))
            script.append(f'class {kind} : Actor {{ Default {{ Scale {scale}; +NOINTERACTION +NOGRAVITY }} States {{ '
                          f'Spawn: {sprite} {frames} 8; Loop; JawClosed: {sprite} A -1; Stop; '
                          f'JawOpen: {sprite} {open_letter} -1; Stop; }} }}')
            put(f'textures/FAUNW{i}.png',label(base,i,name))
        script.append('''class FaunaReviewLens : Actor {
          Default { +NOINTERACTION +NOGRAVITY CameraHeight 0; Height 1; }
          States { Spawn: TNT1 A -1; Stop; }
        }
        class FaunaReviewGuide : EventHandler {
          FaunaReviewLens lens;
          void Detail(int view,int who) {
            if(selected<1 || selected>COUNT) return;
            let subject=ActorIterator.Create(300+selected).Next();
            if(!subject) return;
            static const double shots[]={FRAMING};
            int k=(selected-1)*6+(view==0?0:3);
            double distance=shots[k+2]*(view==0?.72:.45);
            double elevation=view==0?0:60;
            subject.Angle=0;
            if(!lens) lens=FaunaReviewLens(Actor.Spawn('FaunaReviewLens',subject.Pos,NO_REPLACE));
            if(!lens) return;
            double height=shots[k+1]/(selected==4?1.:1.20);
            vector3 target=subject.Pos+(shots[k],0,height);
            lens.SetOrigin(target+(0,-distance*cos(elevation),distance*sin(elevation)),false);
            lens.Angle=90; lens.Pitch=elevation;
            lens.ClearInterpolation();
            players[who].camera=lens;
            Console.Printf("FAUNARIO detail=%d selection=%d",view,selected);
          }
          int selected;
          override void NetworkProcess(ConsoleEvent e) {
            if(level.MapName!="FAUNARIO") return;
            if(e.Name=="fauna_detalle") { Detail(e.Args[0],e.Player); return; }
            if(e.Name=="fauna_boca") {
                for(int n=1;n<=COUNT;n++) {
                    if(selected!=0 && selected!=n) continue;
                    let it=ActorIterator.Create(300+n);
                    let body=it.Next();
                    if(body==null) continue;
                    if(e.Args[0]==0) body.SetStateLabel("JawClosed");
                    else if(e.Args[0]==1) body.SetStateLabel("JawOpen");
                    else body.SetStateLabel("Spawn");
                }
                Console.Printf("FAUNARIO jaw=%d selection=%d",e.Args[0],selected);
                return;
            }
            if(e.Name!="fauna_ver" && e.Name!="fauna_giro" && e.Name!="fauna_paso") return;
            if(e.Name=="fauna_ver") selected=e.Args[0];
            if(e.Name=="fauna_paso") selected=(selected+e.Args[0]+COUNT+1)%(COUNT+1);
            int i=selected; if(i<0 || i>COUNT) return;
            let p=players[e.Player].mo; if(p==null) return;
            players[e.Player].camera=p;
            static const int distance[]={OVERVIEW,78,105,110,147,47,112,85,85,24,77,82,105,DISTANCES};
            static const int pitch[]={0,17,8,7,4,42,9,14,22,9,20,18,-9,PITCHES};
            int x=i==0 ? 0 : FIRST_X+(i-1)*160;
            let itSubject=ActorIterator.Create(300+i);
            let subject=itSubject.Next();
            if(i>0 && subject!=null) {
                int pose=e.Name=="fauna_giro" ? e.Args[0] : 0;
                subject.angle=pose==1 ? 270 : pose==2 ? 0 : 330;
            }
            p.SetOrigin((x,-distance[i],0),false); p.angle=90; p.pitch=pitch[i]; p.vel=(0,0,0);
            int count=0; for(int t=301;t<=300+COUNT;t++) {let it=ActorIterator.Create(t);if(it.Next()!=null)count++;}
            Console.Printf("FAUNARIO view=%d exhibits=%d", i,count);
          }
        }'''.replace('DISTANCES',','.join(str(row['distance']) for row in DOMESTIC)).replace('PITCHES',','.join(str(row['pitch']) for row in DOMESTIC)).replace('FRAMING',', '.join(str(v) for i in range(1,COUNT+1) for v in FRAMING[i])).replace('COUNT',str(COUNT)).replace('FIRST_X',str(FIRST_X)).replace('OVERVIEW',str(OVERVIEW)))
        hud_name='caelum/hud/CaelumHUDOverlay.zs'
        hud=game.read(hud_name).decode('utf8')
        hook=r'(override void RenderOverlay\(RenderEvent event\)\s*\{)'
        hud,hits=re.subn(hook,r'\1\n        if(level.MapName=="FAUNARIO") return;',hud,count=1)
        if hits!=1:
            raise ValueError('Missing HUD overlay entry point')
        put(hud_name,hud)
        put('ZSCRIPT','\n'.join(script))
        put('MODELDEF','\n'.join(models))
        nums='\n'.join(f'{26100+i}=FaunaReviewAnimal{i}' for i in range(1,COUNT+1))
        put('MAPINFO','gameinfo { AddEventHandlers="FaunaReviewGuide" }\nDoomEdNums {\n'+nums+'\n}\nmap FAUNARIO "Galería de animales" { levelnum=211 nointermission }')
        put('maps/FAUNARIO.wad',room())
