"""Render two phases of five painted model bindings under the actual Buenos Aires map lighting."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import time
import zipfile


MODELS=[
    ("Domingo","caelum/data/domingo_modules.modeldef","CaelumDomingoPilotBody","D300"),
    ("Bull","MODELDEF","CaelumBullModelBody","B300"),
    ("Pombero","caelum/data/pombero_combat.modeldef","CaelumBestiary006","MIRN"),
    ("Cuero","caelum/data/cuero_combat.modeldef","CaelumBestiary053","MIRN"),
    ("Nahuelito","caelum/data/nahuelito_combat.modeldef","CaelumBestiary055","MIRN"),
]


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("game",type=Path);parser.add_argument("out",type=Path)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument("--interactive",action="store_true",help="Keep a muted, keyboard-controlled inspection open")
    mode.add_argument("--check-controls",action="store_true",help="Exercise live selection and the held pose, then exit")
    args=parser.parse_args();game=args.game.resolve();out=args.out.resolve();out.mkdir(exist_ok=True,parents=True)
    zs=['version "4.14.2"'];md=[]
    with zipfile.ZipFile(game) as pk3:
        for name,where,cls,sprite in MODELS:
            src=pk3.read(where).decode('utf8')
            m=re.search(r'(?mi)^Model\s+'+cls+r'\s*\{[^}]+\}',src)
            if not m:raise ValueError(cls)
            md.append(m[0].replace('Model '+cls,'Model Atlas906'+name,1))
            zs.append(f'class Atlas906{name} : Actor {{ Default {{Height 64; Radius 16; +NOGRAVITY +NOINTERACTION}} States {{ Spawn: {sprite} A -1; Stop; Walk: {sprite} ABC 6; {sprite} D -1; Stop; Cycle: {sprite} ABCD 6; Loop; }} }}')
    zs.append('''class Atlas906Observer : EventHandler {
        Actor subject;
        override void NetworkProcess(ConsoleEvent e) {
            if(e.Name=="atlas906_animate"){if(subject!=null)subject.SetStateLabel("Walk");return;}
            if(e.Name=="atlas906_cycle" || e.Name=="atlas906_still"){
                if(subject!=null){if(e.Name=="atlas906_cycle")subject.SetStateLabel("Cycle");else subject.SetStateLabel("Spawn");Console.Printf("ATLAS906 CONTROL %s %s",e.Name,subject.GetClassName());}
                return;
            }
            if(e.Name!="atlas906_view" && e.Name!="atlas906_live" && e.Name!="atlas906_frame")return;
            if(e.Name=="atlas906_frame"){if(subject!=null)Console.Printf("ATLAS906 FRAME %s %d",subject.GetClassName(),subject.frame);return;}
            static const String kinds[]={"Atlas906Domingo","Atlas906Bull","Atlas906Pombero","Atlas906Cuero","Atlas906Nahuelito"};
            int i=e.Args[0];if(i<0 || i>=5)return;
            let user=players[e.Player].mo;if(user==null)return;
            if(subject!=null)subject.Destroy();
            user.SetOrigin((1216,768,user.FloorZ),false);
            user.bInvulnerable=true;user.angle=180;user.pitch=i==0 || i==2?-9:i==3?12:4;user.vel=(0,0,0);
            double distance=i==0 || i==2?210:i==1?150:113;
            class<Actor> kind=kinds[i];subject=Actor.Spawn(kind,user.Pos+(-distance,0,0),NO_REPLACE);
            if(subject!=null){subject.angle=35;subject.SetOrigin((subject.Pos.X,subject.Pos.Y,subject.FloorZ),false);
                if(e.Name=="atlas906_live"){subject.SetStateLabel("Cycle");Console.Printf("ATLAS906 LIVE %s",subject.GetClassName());}
            }
        } }''')
    probe=out/"painted.pk3";cmds=["wait 140"]
    with zipfile.ZipFile(probe,"w",zipfile.ZIP_DEFLATED) as z:
        z.writestr("ZSCRIPT","\n".join(zs));z.writestr("MODELDEF","\n".join(md));z.writestr("MAPINFO",'gameinfo {AddEventHandlers="Atlas906Observer"}')
    cfg=out/"review.cfg"
    if args.interactive or args.check_controls:
        bindings=[f'bind {i+1} "netevent atlas906_live {i}"' for i in range(len(MODELS))]
        bindings.extend(['bind p "netevent atlas906_still"','bind r "netevent atlas906_cycle"','bind q "quit"'])
        cmds.append("netevent atlas906_live 0")
        if args.check_controls:
            for i in range(1,len(MODELS)):cmds.extend(["wait 15",f"netevent atlas906_live {i}"])
            cmds.extend(["wait 15","netevent atlas906_still","wait 10","netevent atlas906_cycle","wait 10","quit"])
        if args.interactive:
            print("1 Domingo · 2 Toro · 3 Pombero · 4 Cuero Uñudo · 5 Nahuelito",flush=True)
            print("P para ver la pose fija, R para animar y Q para volver a la terminal.",flush=True)
    else:
        bindings=[]
        for i,(name,*_) in enumerate(MODELS):
            cmds.extend((f"netevent atlas906_view {i}","wait 9","netevent atlas906_frame",f"screenshot {name}-1.png","netevent atlas906_animate","wait 36","netevent atlas906_frame",f"screenshot {name}-2.png","wait 4"))
        cmds.append("quit")
    cfg.write_text("\n".join(["snd_mastervolume 0","r_drawplayersprites false","screenblocks 12",*bindings,"; ".join(cmds)])+"\n")
    ini=out/"private.ini";ini.write_text("[GlobalSettings]\nvid_fullscreen=false\nvid_activeinbackground=true\ni_pauseinbackground=false\nsnd_mastervolume=0\n")
    log=out/"engine.log";exe=os.environ.get("GZDOOM_EXE",r"C:\Program Files (x86)\GZDoom\gzdoom.exe")
    with (out/"stdout.log").open("wb") as stream:
        proc=subprocess.Popen([exe,"-nosound","-noautoload","-iwad",str(game),"-file",str(probe),"-window","-config",str(ini),"-savedir",str(out),
                               "+logfile",str(log),"+map","CABAIRES","+exec",str(cfg)],cwd=out,stdout=stream,stderr=stream)
        end=time.monotonic()+120
        while proc.poll() is None:
            s=log.read_text("utf8",errors="replace") if log.exists() else ""
            if (not args.interactive and time.monotonic()>end) or any(k in s for k in ("Script error","Execution could not continue","VM execution aborted")):proc.terminate();break
            time.sleep(.25)
        if proc.wait():raise RuntimeError(log)
    if args.interactive:return
    if args.check_controls:
        lines=[line for line in log.read_text("utf8",errors="replace").splitlines() if "ATLAS906 LIVE" in line or "ATLAS906 CONTROL" in line]
        expected=["ATLAS906 LIVE Atlas906"+n for n,*_ in MODELS]+["ATLAS906 CONTROL atlas906_still Atlas906Nahuelito","ATLAS906 CONTROL atlas906_cycle Atlas906Nahuelito"]
        if lines!=expected:raise RuntimeError(lines)
        (out/"controls.json").write_text(json.dumps(lines,indent=2)+"\n")
        return
    from PIL import Image,ImageDraw
    result={};contact=Image.new("RGB",(5*260,2*175),(30,36,36));draw=ImageDraw.Draw(contact)
    text=log.read_text("utf8",errors="replace")
    for i,(name,*_) in enumerate(MODELS):
        frames=[int(v) for v in re.findall('ATLAS906 FRAME Atlas906'+name+r' (\d+)',text)]
        if len(set(frames))!=2:raise ValueError((name,frames))
        result[name]=frames
        for j in range(2):
            im=Image.open(out/f"{name}-{j+1}.png").convert("RGB");w,h=im.size
            im=im.crop((w*.29,h*.04,w*.71,h*.91));im.thumbnail((248,148))
            x=i*260+(260-im.width)//2;y=j*175;contact.paste(im,(x,y))
            draw.text((i*260+8,y+150),f"{name}  /  {frames[j]}",fill="#f5e6c4")
    contact.save(out/"animated-skins.jpg",quality=88)
    (out/"result.json").write_text(json.dumps({"engine":"GZDoom 4.14.2","map":"CABAIRES","game_sha256":hashlib.sha256(game.read_bytes()).hexdigest(),
        "frames":result,"scope":"Diagnostic animation states reuse the exact packaged MODELDEF bindings in the existing city. This checks appearance, not combat AI."},indent=2)+"\n")


if __name__=="__main__":main()
