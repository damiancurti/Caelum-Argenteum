"""Pipe prop and an explicit reusable cue for the social and player rigs."""
from types import SimpleNamespace
from sculpt import SRC, PATH, PLATE, Shell, pipe, pack, np, material
from render_native_sprites import render


def register(sheet):
    sheet.HANDS.update({
        "bowl": ((26,19,111),sheet.LOW,sheet.IN),
        "raisePipe": ((32,11,129),sheet.OUT,sheet.IN),
        "drawPipe": ((26,8,146),sheet.HIGH,sheet.IN),
        "restPipe": ((31,17,131),sheet.OUT,sheet.IN)
    })
    sheet.POSES.update({
        "bowl": ("bowl","",(0,0,0),0,0,.49),
        "raisePipe": ("raisePipe","",(0,3,0),0,0,.68),
        "drawPipe": ("drawPipe","",(0,0,0),0,0,.72),
        "restPipe": ("restPipe","",(0,-8,0),-3,0,.6)
    })
    sheet.CLIPS["smoke"]=("Fumar en pipa",sheet.LONG,False,[
        (0,"home"),(.14,"bowl"),(.29,"raisePipe"),(.39,"drawPipe"),
        (.59,"drawPipe"),(.75,"restPipe"),(.9,"bowl"),(1,"home")])


def pose(r,v,sheet,bones,held,rot):
    # Same right-hand target used by the arm solver, with the bowl offset
    # toward the curled fingertips. The stem points back to the lips.
    h=bones["handR"]
    r[held]=rot(0,0,-18)
    v[held]=r[h]@(np.array(sheet.PALM)*[1,-1,1])+v[h]+[-15.2,8,2.8]


def prop(files,models,joints,grip,encode):
    shell=pipe(False)
    bank=[]
    shell.attach(bank,lambda p:p[None])
    # Use a single atlas and joint in the inventory prop. Reserve glowing
    # embers for the supernatural bone pipe.
    label,shader,uv,tri,p=bank[0]
    base=p[0]*1.21
    surface=SimpleNamespace(positions=[base],uv=np.frombuffer(uv,"<f4").reshape(-1,2),faces=tri)
    files['models/caelum/social/pipe.iqm']=encode([surface],*models.rigid(len(base),grip),joints)
    ground=base-[8,0,base[:,2].min()]
    name=PATH+'/pipe.md3'
    files[name]=pack('pipe',[(label,shader,uv,tri,ground[None])])
    (SRC/name).write_bytes(files[name])
    for file,angle,elev,density in [("pipe",1.16,.29,5.),("pipe_view",2.68,.47,26.)]:
        im,_,_=render([(name,None,{},0,(1,1,1))],angle,elev,density=density,ceiling=520)
        path=SRC/'graphics/caelum/icons'/(file+'.png')
        im.save(path,compress_level=7)
    # Share the social clips but keep the player's real face, hair and armour.
    lines=['Model CaelumPlayer {','    Path "models/caelum/social"',
           '    CorrectPixelStretch ModelsAreAttachments DontCullBackFaces NoInterpolation']
    lines.extend(f'    Model {i} "players/b0_shirt.iqm"' for i in range(14))
    lines.append('    Animation 0 "motion.iqm"')
    lines.extend(f'    FrameIndex QP0A A {i} 0' for i in range(1,14))
    return lines


def save_motion(files,lines,start,half,length):
    for j in range((length+1)*2):
        offset=j%(length+1)
        sample=start+offset+(half if j>length else 0)
        lines.append(f'    FrameIndex QP0{chr(65+j//26)} {chr(65+j%26)} 0 {sample}')
    lines.extend(['}', 'Model CaelumSmokingPipe {',f'    Path "{PATH}"',
                  '    Model 0 "pipe.md3"','    CorrectPixelStretch DontCullBackFaces',
                  '    FrameIndex QPIP A 0 0','}'])
    files['caelum/data/pipe.modeldef']=('\n'.join(lines)+'\n').encode()
