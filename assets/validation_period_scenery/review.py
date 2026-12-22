"""Build an isolated GZDoom comparison room. No profile or campaign files required."""
from pathlib import Path
import struct
import sys
import json
from zipfile import ZipFile, ZipInfo

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'generators'))
from period_nature import TREES,ROCKS,COUNT,NATURE


def room():
    lines=['namespace="zdoom";','thing {type=1;x=-500.;y=0.;angle=0;skill1=true;skill2=true;skill3=true;skill4=true;skill5=true;single=true;}',
           'sector {texturefloor="CXPASOLI";textureceiling="F_SKY1";heightceiling=4096;lightlevel=222;}']
    for i,(x,y) in enumerate([(-12000,-9000),(-12000,9000),(12000,9000),(12000,-9000)]):
        lines.extend([f'vertex {{x={x}.0;y={y}.0;}}','sidedef {sector=0;texturemiddle="CXPASOLI";}',
                      f'linedef {{v1={i};v2={(i+1)%4};sidefront={i};blocking=true;special=9;}}'])
    body='\n'.join(lines).encode('ascii')
    return struct.pack('<4sII',b'PWAD',3,12+len(body))+body+b''.join(
        struct.pack('<II8s',pos,n,label) for pos,n,label in
        [(12,0,b'CAPATIO'),(12,len(body),b'TEXTMAP'),(12+len(body),0,b'ENDMAP')])


def catalogue():
    trees=TREES[12:]+TREES[:12]
    stones=['Granito','Arenisca','Basalto','Cuarzo','Costa']
    houses='models/caelum/architecture/period'
    vehicles='models/caelum/vehicles'
    data=[
        [(t.species.title(),NATURE,'environment_'+t.file_stem+'_',COUNT,
          round(t.crown_radius*2.7),round(t.height*1.55),round(t.height*.43)) for t in trees],
        [(name,NATURE,'environment_'+s.file_stem+'_',COUNT,round(s.width*1.6),
          round(max(s.width,s.height)*1.65),round(s.height*.47)) for s,name in zip(ROCKS,stones,strict=True)],
        [(name,houses,style,COUNT,1610,1430,79,180) for name,style in
         [('Pueblo','town'),('Ribera','river'),('Campo','rural')]],
        [('Carreta',vehicles,'period_covered_cart',1,0,182,49,14)],
        [('Ferrocarril',vehicles,'period_steam_train',1,0,425,71,7)],
        [('Velero',vehicles,'period_merchant_ship',1,0,380,157,-15)],
        [(label,'models/caelum/siege','period_siege_ram_',3,225,145,40,78)
         for label in ('Ariete','Ariete grande')],
        [('Barracas','','',8,270,166,47)],
        [('Arbustos',NATURE,'land_resources_fiber_bush_',COUNT,89,87,23)]]
    for i,items in enumerate(data,1):
        n=len(items)
        yield f'if(category=={i}) {{ page=(page+{n})%{n};'
        for j,values in enumerate(items):
            args=','.join(json.dumps(v,ensure_ascii=False) for v in values)
            yield f'if(page=={j})Exhibit(user,{args});'
        yield '}'


def figures():
    # Show the original pose and diffuse image beside the current game model.
    root=HERE.parents[1]/'src/models/caelum'
    groups=[
        [('troops',f'uniform{i}_{weapon}',f'uniform{i}',pose)
         for i in range(4) for weapon,pose in [('blade',0),('rifle',18)]]
        +[('troops','uniform0_blade','uniform0',pose) for pose in (9,31,10,32,11)],
        [('enemy_attacks','rat','ratga',pose) for pose in [None,*range(8)]]
        +[('creatures/rat',stem,skin,frame) for stem,skin,frame in
         [('rat_idle_jaw','ratga',0),('rat_idle_jaw','ratga',2),('ratgb','ratgb',0),
          ('ratgd','ratgd',0),('ratge','ratge',0),('slrta','slrta',0),('ratgm','ratgm',0)]],
    ]
    aliases={}
    classes=[]
    models=[]
    calls=[]
    for category,items in enumerate(groups,10):
        count=len(items)
        calls.append(f'if(category=={category}) {{ page=(page+{count})%{count};')
        for j,(folder,stem,skin,pose) in enumerate(items):
            old='prior_'+skin+'.png'
            source='creatures/rat' if folder=='enemy_attacks' else folder
            aliases[f'models/caelum/{folder}/{old}']=(root/source/(skin+'.png')).read_bytes()
            for prefix,texture in [('Before',old),('After',skin+'.png')]:
                cls=f'{prefix}{category}Test{j}'
                motion=''
                if pose is None:
                    # Six ticks of preparation and eight of recovery, then a
                    # short pause at rest for the private comparison only.
                    def replay(speed):
                        steps=' '.join(f'RABT {key} {ticks*speed};'
                                       for key,ticks in zip('ABCDEFGH',(2,1,2,1,2,2,2,2),strict=True))
                        return steps+' RABT H 35; Loop;'
                    motion='States { Spawn: '+replay(1)+' SlowBite: '+replay(4)+' }'
                    frames=' '.join(f'FrameIndex RABT {key} 0 {i}' for i,key in enumerate('ABCDEFGH'))
                else:frames=f'FrameIndex CDLS A 0 {pose}'
                classes.append(f'class {cls} : PeriodPiece {{ {motion} }}')
                mesh=stem if prefix=='Before' else 'woven_'+stem
                binding='' if prefix=='After' and (category==10 or folder=='enemy_attacks') else f'Skin 0 "{texture}" '
                models.append(f'Model {cls} {{ Path "models/caelum/{folder}" Model 0 "{mesh}.md3" '
                              f'{binding}Scale 1 1 1 CorrectPixelStretch DontCullBackFaces {frames} }}')
            calls.append(f'if(page=={j})Compare(user,"Before{category}Test{j}","After{category}Test{j}");')
        calls.append('}')
    return aliases,'\n'.join(classes),'\n'.join(models),'\n'.join(calls)


def prepare(out, initial=8):
    out=Path(out)
    out.mkdir(parents=True,exist_ok=False)
    code=(HERE/'viewer.zs').read_text('utf8').replace('// GENERATED','\n'.join(catalogue()))
    aliases,classes,models,commands=figures()
    code=code.replace('// FIGURES',commands)+'\n'+classes+'\n'
    with ZipFile(out/'gallery.pk3','w') as archive:
        for path,blob in aliases.items():
            archive.writestr(ZipInfo(path),blob)
        for file,data in [('ZSCRIPT',code),('MAPS/CAPATIO.WAD',room()),
             ('MAPINFO','GameInfo { AddEventHandlers="PeriodQA" }\nmap CAPATIO "Patio de muestras" { sky1="CAH02D",0 sky2="CCFAIR",0 doublesky music="" }\n'),
             ('MODELDEF','Model PeriodPiece { Path "models/caelum/architecture/period" Model 0 "town0.obj" Scale 1 1 1 CorrectPixelStretch DontCullBackFaces FrameIndex CDLS A 0 0 }\n'+models+'\n')]:
            archive.writestr(ZipInfo(file),data)
    (out/'review.ini').write_text(
        '[GlobalSettings]\nsnd_mastervolume=0.05\ni_soundinbackground=true\n'
        'vid_fullscreen=false\nvid_preferbackend=1\ni_pauseinbackground=false\n'
        'vid_activeinbackground=true\nvid_lowerinbackground=false\nvid_maxfps=60\n'
        'language=es\nr_models=true\n',encoding='ascii')
    cfg=['vid_maxfps 60','crosshair 0','screenblocks 12','r_drawplayersprites false','con_notifytime 3']
    for i,key in enumerate(list('12345678')+['rightarrow','leftarrow','z','x','r','v','0','F1','F2'],1):
        cfg.append(f'bind {key} "netevent qa_show {i}"')
    cfg.append(f'wait 70;netevent qa_show {initial}')
    (out/'review.cfg').write_text('\n'.join(cfg)+'\n',encoding='ascii')
