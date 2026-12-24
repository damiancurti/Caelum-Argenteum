"""Isolated before/after material gallery using both real MODELDEF frame banks."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import zipfile

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from assets.validation_1117.terminal import ENGINE, room

CAST=[
    ("Mandinga","Mandinga","MIIDA","MIRN","BAMT"),
    ("TravelBandit","Bandido con machete","Z1P2A","Z1P4","Z1P3"),
    ("TravelCarbineBandit","Bandido con carabina","Z1Q2A","Z1Q4","Z1Q1"),
    ("Rulo","Rulo","RUIDA","RURN","RULO"),
    ("Caella","Caella","CAIDA","CARN","CAEL"),
    ("Argento","Argento","ARIDA","ARRN","ARGO"),
    ("Ronnie","Ronnie","ROIDA","RORN","RONI"),
]


def fixture(game,out):
    old=[];new=[];poses=[];names=[];heights=[];models=[];actors=[]
    with zipfile.ZipFile(game) as pk:
        banks=[]
        for source in ("native_creatures","enemy_attacks","painted_figures","resident_models"):
            filename=f"caelum/data/{source}.modeldef"
            assert pk.read(filename)==(ROOT/"src"/filename).read_bytes()
            banks+=re.findall(r"^Model (\w+)(\s*\{[^}]+\})",pk.read(filename).decode(),re.M)
        for i,(key,name,idle,walk,hit) in enumerate(CAST):
            prefix="Caelum"+key
            included=[body for cls,body in banks if cls==prefix]
            assert included and all('"models/caelum/cast"' in body for body in included)
            names.append('"'+name+'"')
            frames=re.findall(r"FrameIndex (\w{4}) (\w) 0 (\d+)","\n".join(included))
            take=lambda spr,letters:"".join(s+c for s,c,_ in frames if s==spr and c in letters)
            sequence=[idle,take(walk,"ABCD"),take(hit,"ABCDEFGH" if i<3 else "ACDEF")]
            assert all(sequence),sequence
            poses.extend('"'+s+'"' for s in sequence)
            heights.append(str([66.,54.,54.,74.7,49.8,62.2,62.2][i]))
            # Both sides use the same physical scale. Only the legacy binding
            # forces a model-wide skin. The original files remain in the game.
            for before,classes in ((True,old),(False,new)):
                label=f"Cast{'Old' if before else 'New'}{i}"
                classes.append("'"+label+"'")
                scale=[.3125,.409091,.409091,.454545,.409091,.409091,.409091][i]
                actors.append(f"class {label} : Actor {{ Default {{ +NOINTERACTION +NOGRAVITY Scale {scale}; }} States {{ Spawn: {idle[:4]} A -1; Stop; }} }}")
                for block in included:
                    stem=re.search(r'Model 0 "([^"]+)\.md3"',block)[1]
                    if before:
                        block=block.replace('Path "models/caelum/held/players"', 'Path "models/caelum/players/gear"')
                        folder=("enemy_attacks" if stem=="mandinga" else "creatures/mandinga") if i==0 else ("troops" if i<3 else "residents")
                        block=block.replace('models/caelum/cast','models/caelum/'+folder)
                        if stem!="mandinga":
                            texture="bandit0" if i in (1,2) else stem
                            entry=f'Model 0 "{stem}.md3"'
                            block=block.replace(entry,entry+f'\n    Skin 0 "{texture}.png"')
                    models.append("Model "+label+block)
    script=Path(__file__).with_name("room.zs").read_text(encoding="utf8")
    for token,rows in (("OLD",old),("NEW",new),("HEIGHT",heights),("NAMES",names),("POSES",poses)):
        script=script.replace("@"+token+"@",",".join(rows))
    stage=room().replace(b'heightceiling=240',b'heightceiling=440').replace(b'lightlevel=208',b'lightlevel=240')
    for oldtile in (b'CMIN01',b'CMST01',b'CMST02'):
        stage=stage.replace(oldtile,b'CACAST')
    with zipfile.ZipFile(out/"room.pk3","w") as z:
        z.writestr("ZSCRIPT",'version "4.14.2"\n'+"\n".join(actors)+'\n#include "room.zs"\n')
        z.writestr("room.zs",script)
        z.writestr("MODELDEF","\n".join(models)+"\n")
        z.writestr("MAPINFO",'gameinfo { AddEventHandlers="CACastRoom" }\nmap MAROOM "Materiales" { nointermission }\n')
        z.writestr("maps/MAROOM.wad",stage)
        z.writestr("TEXTURES",'Texture "CACAST", 128, 128 { Patch "graphics/caelum/textures/mansion/CMIN01.png", 0, 0 { Blend "20303B", 0.87 } }\n')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game",type=Path,required=True)
    parser.add_argument("--engine",type=Path,default=ENGINE)
    parser.add_argument("--check",action="store_true")
    args=parser.parse_args()
    game=args.game.resolve(strict=True)
    out=ROOT/"build/1121-tests"/str(time.time_ns())
    out.mkdir(parents=True)
    print(out,flush=True)
    fixture(game,out)
    (out/"session.ini").write_text("""[GlobalSettings]
vid_fullscreen=false
vid_preferbackend=1
vid_activeinbackground=true
i_pauseinbackground=false
vid_lowerinbackground=false
i_soundinbackground=true
snd_mastervolume=0.05
snd_musicvolume=0
vid_maxfps=60
language=es
show_messages=false
""")
    cfg=['wait 75','event cast_close','netevent cast_setup','wait 10','event cast_close',
         'r_drawplayersprites 0','crosshair 0','fov 90','show_messages 0']
    for button,action in (("uparrow","pick -1"),("downarrow","pick 1"),("leftarrow","turn -1"),
                          ("rightarrow","turn 1"),("space","motion"),("t","spin"),("enter","zoom"),("r","reset")):
        cfg.append(f'bind {button} "netevent cast_{action}"')
    if args.check:
        for i in range(7):
            if i:cfg+=["netevent cast_pick 1"]
            for cmd,view in [("reset","body"),("zoom","face"),("turn 4","side"),("zoom","coat"),
                             ("zoom","far"),("reset","front"),("motion","walk"),("motion","hit")]:
                cfg+=["netevent cast_"+cmd,"wait 9",f"screenshot {i}_{view}.png","wait 2"]
        cfg+=["wait 5","quit"]
    else:cfg+=["wait 22","screenshot preview.png"]
    (out/"start.cfg").write_text("; ".join(cfg)+"\n")
    cmd=[str(args.engine.resolve(strict=True)),"-noautoload","-iwad",str(game),"-file",str(out/"room.pk3"),
         "-config",str(out/"session.ini"),"-savedir",str(out),"-window","-width","1280","-height","720",
         "+logfile",str(out/"engine.log"),"+map","MAROOM","+exec",str(out/"start.cfg")]
    startup=subprocess.STARTUPINFO()
    env=os.environ.copy()
    if args.check:
        env["ALSOFT_DRIVERS"]="null"
        startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow=4
    with (out/"output.log").open("wb") as log:
        proc=subprocess.Popen(cmd,cwd=out,stdout=log,stderr=subprocess.STDOUT,startupinfo=startup,env=env)
        print("GZDoom",proc.pid,flush=True)
        try:code=proc.wait(timeout=115 if args.check else None)
        except subprocess.TimeoutExpired:
            proc.terminate()
            raise
    if code:raise SystemExit(f"Engine error {code}. See {out}")
    if args.check:
        log=(out/'engine.log').read_text(encoding='utf8',errors='replace')
        assert len(list(out.glob("*.png")))==56 and log.count('CAST READY')==7 and 'CAST FAIL' not in log
        print("PASS 7 pairs / 56 views")


if __name__=="__main__":
    main()
