"""Open the muted native review menu and compare the shipped 3D and sprite poses."""
import argparse
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import tempfile
import zipfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path[:0]=[str(ROOT/"assets/generators"),str(ROOT/"assets/validation_animation_hall")]
from bake_world_figures import ALIASED, DATA, SRC, actor_code, bindings, read_blocks, world_jobs
from bake_player_sprites import bank
from render_native_sprites import mesh
import room
from families import bindings as player_model


def make_pair(folder):
    roster=room.roster()
    all_models=bindings()
    labels=[];classes=[];starts=[];counts=[];sizes=[];native=[];sprites=[]
    models=[]
    def add(label,cls,scale,sequence):
        labels.append(label);classes.append(cls);sizes.append(round(float(scale),5))
        starts.append(len(native));counts.append(len(sequence))
        for left,right in sequence:
            native.append(left);sprites.append(right)
    for i in range(14):
        sequence=[]
        for sample in range(93):
            if sample<33:
                frame=chr(65+sample%26)
                left=f"P{sample//26:03}"+frame
                right=f"P{i*6+sample//26:03}"+frame
            else:
                j=sample-33;frame=chr(65+j%26)
                left=("J9PA","J9PB","J9PC")[j//26]+frame
                right="Y"+bank(i*18+j//26)+frame
            sequence.append((left,right))
        cls=f"ReviewForm{i}"
        models.append(player_model(i).replace(f"Model HallForm{i}",f"Model {cls}"))
        add(roster[i][1],cls, .46,sequence)
    titles=dict(roster[14:]);titles["CaelumBullModelBody"]="Toro"
    actors=world_jobs()
    for actor in actors:
        states=all_models[actor]
        prefixes=sorted({p for p,f in states})
        def right(p):
            return actor_code(actor,prefixes.index(p)) if actor.startswith("CaelumBestiary") or actor in ALIASED else p
        keys=list(states)
        # Start with upright idle. Some original MODELDEFs list death first.
        keys.sort(key=lambda k:(0 if k[0] in ("MIID","ZUID","PAID","DOID","RUID","B300","CAID","ARID","ROID") else 1,k))
        parts=list(states[keys[0]].values())
        height, radius = 18.0, 1.0
        for name, _, _, frame, axes in parts:
            for surface in mesh(name):
                points = surface.positions[frame] * axes
                height = max(height, points[:, 2].max())
                radius = max(radius, (points[:, 0]**2 + points[:, 1]**2).max()**0.5)
        # Leave space between long quadrupeds when they turn broadside.
        scale = min(78 / height, 39 / radius)
        add(titles.get(actor,actor), "Review"+actor,scale,[(p+f,right(p)+f) for p,f in keys])
    for actor,block in read_blocks(SRC/"MODELDEF"):
        if actor in actors:models.append("Model Review"+actor+" {"+block+"}")
    def constants(values):
        return ",".join(json.dumps(v,ensure_ascii=False) for v in values)
    script=(HERE/"compare.zs").read_text("utf8")
    for key,val in dict(COUNT=str(len(labels)),LABELS=constants(labels),CLASSES=constants(classes),STARTS=constants(starts),
                        COUNTS=constants(counts),SCALES=constants(sizes),NATIVE=constants(native),SPRITES=constants(sprites)).items():
        script=script.replace("@"+key+"@",val)
    script+="\n"+"\n".join(f"class {cls} : AtelierFigure {{}}" for cls in classes)
    out=folder/"comparar.pk3"
    with zipfile.ZipFile(out,"w",compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("MAPINFO",'GameInfo { PlayerClasses="AtelierVisitor" EventHandlers="AtelierReview" StatusBarClass="BaseStatusBar" }\nmap ATELIER "Comparador de modelos y sprites" { nointermission }')
        z.writestr("maps/ATELIER.wad",room.make_room([(0,0)]))
        z.writestr("ZSCRIPT",script)
        z.writestr("MODELDEF","\n".join(models))
    return out


def run(game,folder,files,mapname,commands,private=False):
    cfg=folder/"review.cfg"
    cfg.write_text("\n".join(commands)+"\n",encoding="utf8")
    engine=os.environ.get("GZDOOM_EXE",r"C:\Program Files (x86)\GZDoom\gzdoom.exe")
    cmd=[engine,"-nosound","-noautoload","-noerrordialog","-iwad",str(game),
         "-file",*[str(p) for p in files],"-config",str(folder/"review.ini"),"-savedir",str(folder),"-shotdir",str(folder),
         "-window","-width","1280","-height","720","-stdout","+language","es","+vid_rendermode","4",
         "+snd_mastervolume","0","+i_pauseinbackground","0","+vid_activeinbackground","1","+vid_lowerinbackground","0",
         "+logfile",str(folder/"motor.log"),"+map",mapname,"+exec",str(cfg)]
    if private:
        sys.path.insert(0,str(ROOT/"assets/validation_urban_door_visibility"))
        from check_street_views import run_private
        status=run_private(cmd,folder,folder/"motor.log",time.monotonic()+160)
    else:
        with (folder/"console.log").open("wb") as log:
            status=subprocess.run(cmd,cwd=folder,stdout=log,stderr=log).returncode
    output=(folder/"motor.log").read_text("utf8",errors="replace")
    if status or "VM execution aborted" in output or "Execution could not continue" in output or mapname+" -" not in output:
        raise ValueError(f"GZDoom: {folder/'motor.log'}")


def pair(game,folder,checks):
    cmds=['show_messages false','crosshair 0','screenblocks 12','r_drawplayersprites 0','bind pgdn "netevent atelier_next 1"',
          'bind pgup "netevent atelier_next -1"','bind r "netevent atelier_turn 1"',
          'bind space "netevent atelier_pause"','bind leftarrow "netevent atelier_pose -1"',
          'bind rightarrow "netevent atelier_pose 1"','bind home "netevent atelier_go 0"',
          'bind end "netevent atelier_go 14"']
    if checks:
        cmds+=['wait 90; netevent atelier_pause; wait 5; screenshot par-inicial.png; netevent atelier_go 1; wait 45; screenshot jugadora.png; netevent atelier_turn 2; wait 45; screenshot jugadora-lado.png; netevent atelier_go 14; wait 45; screenshot enemigo.png; netevent atelier_next 1; wait 45; screenshot enemigo2.png; wait 4; quit']
    run(game,folder,[make_pair(folder)],"ATELIER",cmds,checks)


def first_person(game,folder,checks=False):
    base=(ROOT/"assets/validation_541/session.zs").read_text("utf8")
    # Preserve the review scenario's native item creation/equip/reload paths.
    base=base.replace("return kinds[Clamp(Choice,0,8)];","return Choice;")
    action=(HERE/"equipment.zs").read_text("utf8")
    path=folder/"equipo.pk3"
    with zipfile.ZipFile(path,"w",zipfile.ZIP_DEFLATED) as z:
        z.writestr("MAPINFO",'GameInfo { AddEventHandlers="AtelierEquip" }\nmap ATELIER "Prueba de equipo" { nointermission }')
        z.writestr("maps/ATELIER.wad",room.make_room([(0,0)]))
        z.writestr("ZSCRIPT",'version "4.10"\n'+base+"\n"+action)
    cmds=['bind pgdn "netevent atelier_weapon 1"','bind pgup "netevent atelier_weapon -1"',
          'bind t "netevent atelier_tier 1"','bind r "+reload"','bind mouse1 "+attack"',
          'bind i "event ca_inventory_open"','screenblocks 10','r_drawplayersprites 1']
    if checks:
        cmds+=['wait 100; screenshot agarre.png; netevent atelier_weapon 1; wait 10; netevent atelier_weapon 1; wait 60; +attack; wait 4; -attack; +reload; wait 8; -reload; screenshot recarga.png; event ca_inventory_open; wait 10; screenshot inventario.png; wait 5; quit']
    run(game,folder,[path],"ATELIER",cmds,checks)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game",type=Path,default=ROOT/"build/atelier/entrega-5.18.56/caelum_argenteum.ipk3")
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--pair",action="store_true")
    parser.add_argument("--check-equipment",action="store_true")
    opt=parser.parse_args();game=opt.game.resolve(strict=True)
    runs=ROOT/"build/atelier/revision";runs.mkdir(parents=True,exist_ok=True)
    while True:
        if opt.check_equipment:choice="2"
        elif opt.check or opt.pair:choice="1"
        else:
            print("\n1  Comparar modelos y sprites de jugadores y enemigos\n2  Primera persona e inventario (RePag/AvPag: arma, T: tier, R: recargar)\n3  Probador de armas y armaduras\n4  Sala de animaciones\n0  Salir\n",flush=True)
            choice=input("Elegí una prueba: ").strip()
        if choice=="0":return
        if choice not in {"1","2","3","4"}:continue
        folder=Path(tempfile.mkdtemp(prefix="prueba-",dir=runs)).resolve()
        if choice=="1":pair(game,folder,opt.check)
        elif choice=="2":first_person(game,folder,opt.check_equipment)
        else:
            script=ROOT/("assets/validation_v5_18_15/fitting_room.py" if choice=="3" else "assets/validation_animation_hall/room.py")
            subprocess.run([sys.executable,str(script),"--game",str(game),"--output",str(folder)],check=True)
        if opt.check or opt.pair or opt.check_equipment:return

if __name__=="__main__":
    main()
