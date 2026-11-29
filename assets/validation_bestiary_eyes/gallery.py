"""Inspect twenty production bestiary meshes from two native model angles on a muted private desktop."""
import argparse
import json
import math
from pathlib import Path
import re
import sys
import time
import zipfile
from PIL import Image,ImageDraw,ImageFont

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/"assets/validation_v5_18_27"),str(ROOT/"assets/validation_urban_door_visibility")]
from exhibit import make_wad
from check_street_views import run_private


def gallery(game,data,out,overlay=True,*,include_teju=True,archive_members=(),angles=(0,1),wait_ticks=(40,18)):
    data=dict(data)
    for head in range(7 if include_teju else 0):
        teju=data["teju_jagua"]
        options=[v for v in teju["sightlines"] if v["label"].startswith(f"h{head}_")]
        v=min(options,key=lambda eye:(eye["clearance_angle"],eye["direction"][1]))
        data[f"teju-head-{head+1}"]=dict(teju,camera_anchor=v["native_pupil"],normal=v["direction"])
    out.mkdir(parents=True,exist_ok=True);fixture=out/"profile.pk3"
    scripts=['version "4.14.2"'];bindings=[];cases=[];commands=["wait 55","screenblocks 12","fov 45","crosshair 0","con_notifytime 0","r_drawplayersprites false"]
    wad='namespace="ZDoom";\n'
    for x,y in [(-512,-512),(-512,512),(512,512),(512,-512)]:wad+=f'vertex {{ x={x}; y={y}; }}\n'
    for i in range(4):wad+=f'linedef {{v1={i};v2={(i+1)%4};sidefront={i};blocking=true;}}\nsidedef {{ sector=0; texturemiddle="CMWD01"; }}\n'
    wad+='sector {heightfloor=0;heightceiling=512;texturefloor="CMGR02";textureceiling="CMWD01";lightlevel=230;}\nthing {type=1;x=0;y=-180;skill1=true;skill2=true;skill3=true;skill4=true;skill5=true;single=true;}\n'
    with zipfile.ZipFile(fixture,"w",compression=zipfile.ZIP_DEFLATED) as z:
        for member in sorted(archive_members):
            z.write(ROOT/"src"/member,member)
        for i,(name,r) in enumerate(data.items()):
            path=Path(r["model"]);actor=f"Eye970Figure{i}"
            scripts.append(f"class {actor}:Actor {{Default {{+NOINTERACTION +NOGRAVITY}} States {{Spawn: ACPY A -1; Stop;}}}}")
            bindings.append(f'Model {actor} {{Path "{path.parent.as_posix()}" Model 0 "{path.name}" CorrectPixelStretch DontCullBackFaces FrameIndex ACPY A 0 {r.get("frame",0)}}}')
            if overlay:z.write(ROOT/"src"/path,r["model"])
            x,y,zpos=r["camera_anchor"];nx,ny,nz=r["normal"]
            angle=math.degrees(math.atan2(ny,nx));tilt=math.degrees(math.asin(nz))
            dist=r.get("distance",max(12,r["eye_radius_md3"]*13))
            cases.append(f'case {i}: {{subject=Actor.Spawn("{actor}",(0,0,0),NO_REPLACE); target=({x:.4f},{y:.4f},{zpos/1.2-8:.4f}); angle={angle:.4f}; tilt={tilt:.4f};d={dist:.4f};break;}}')
            for a in angles:
                commands+=[f"netevent eye970 {i} {a}",f"wait {wait_ticks[0]}",f"screenshot {name}-{a}.png",f"wait {wait_ticks[1]}"]
        commands.append("quit")
        scripts.append('''class Eye970Camera:Actor {Default {+NOINTERACTION +NOGRAVITY} States {Spawn:TNT1 A -1;Stop;}}
class Eye970Guide:EventHandler {
    Actor eye,subject;
    override void NetworkProcess(ConsoleEvent e) {
        if(e.Name!="eye970" || level.MapName!="OJO970")return;
        if(subject)subject.Destroy();
        vector3 target=(0,0,0); double angle=0,tilt=0,d=20;
        switch(e.Args[0]){'''+''.join(cases)+'''}
        if(!subject)return;subject.angle=0;
        if(!eye)eye=Actor.Spawn("Eye970Camera",target,NO_REPLACE);
        angle+=e.Args[1]*30;
        vector3 offset=(cos(angle)*cos(tilt)*d,sin(angle)*cos(tilt)*d,sin(tilt)*d);
        eye.SetOrigin(target+offset,false); eye.angle=angle+180;eye.pitch=tilt;players[e.Player].camera=eye;
        Console.Printf("EYE970 %d %d",e.Args[0],e.Args[1]);
    }
}''')
        z.writestr("maps/OJO970.wad",make_wad(wad))
        z.writestr("ZSCRIPT","\n".join(scripts));z.writestr("MODELDEF","\n".join(bindings))
        z.writestr("MAPINFO",'gameinfo {AddEventHandlers="Eye970Guide"}\nmap OJO970 "Model inspection" {levelnum=210 nointermission}')
    cfg=out/"commands.cfg";cfg.write_text("snd_mastervolume 0\ni_pauseinbackground false\nvid_activeinbackground true\n"+"; ".join(commands))
    ini=out/"private.ini";ini.write_text("[GlobalSettings]\nsnd_mastervolume=0\nvid_preferbackend=1\nvid_fullscreen=false\n")
    log=out/"engine.log"
    engine=Path("C:/Program Files (x86)/GZDoom/gzdoom.exe")
    cmd=[str(engine),"-noautoload","-nosound","-iwad",str(game),"-file",str(fixture),"-config",str(ini),"-savedir",str(out),
         "-shotdir",str(out),"-window","-width","960","-height","540","+logfile",str(log),"+map","OJO970","+exec",str(cfg)]
    code=run_private(cmd,out,log,time.monotonic()+max(260,len(data)*5))
    content=log.read_text(encoding="utf8",errors="replace")
    if code or any(not (out/f"{name}-{a}.png").is_file() for name in data for a in angles) or len(set(re.findall(r"Captured ([\w-]+\.png)",content)))!=len(data)*len(angles):raise ValueError(f"Native bestiary display failed: {log}")
    for a in angles:
        sheet=Image.new("RGB",(1200,math.ceil(len(data)/4)*175),(33,29,27));draw=ImageDraw.Draw(sheet)
        for i,name in enumerate(data):
            im=Image.open(out/f"{name}-{a}.png").convert("RGB")
            im.thumbnail((300,150));x=i%4*300;y=i//4*175
            sheet.paste(im,(x,y));draw.text((x+7,y+151),name.replace("_"," "),fill="#ffedd2",font=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",14))
        sheet.save(out/f"native-{a}.jpg",quality=91)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for n in ("game","geometry","out"):parser.add_argument(n,type=Path)
    parser.add_argument("--packed",action="store_true")
    a=parser.parse_args();gallery(a.game.resolve(),json.loads(a.geometry.read_bytes()),a.out.resolve(),not a.packed)
