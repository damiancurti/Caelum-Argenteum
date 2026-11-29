"""Detect sprite fallbacks on actual resident classes and compare native attacks and death saves."""
import argparse
import io
import json
from pathlib import Path
import re
import shutil
import sys
import time
import zipfile

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT/"assets/validation_urban_door_visibility"), str(ROOT/"assets/validation_v5_18_27")]
from check_street_views import ENGINE, run_private
from exhibit import make_wad

CAST = (
    ("CaelumArgento", "ARID ARRN ARGO RSAR"),
    ("CaelumCaella", "CAID CARN CAEL RSCA"),
    ("CaelumRonnie", "ROID RORN RONI RSRO"),
    ("CaelumRulo", "RUID RURN RULO RSRU"),
    ("CaelumPrisonerUnitario", "PUNI PUNC PUNL PUNR"),
    ("CaelumPrisonerFederal", "PFED PFEC PFEL PFER"),
    ("CaelumPrisonerBestia", "PBES PBRN PBEL PBER"),
    ("CaelumPrisonerTarot", "PTAR PTRN PTEL PTER"),
    ("CaelumPalomo", "PAID PAWK PARN PALM PLLF PLAG PLJY PLSP PLSD PLTH PLDF RSPA"),
)
GROUPS = (
    tuple(name for name,_ in CAST),
    ("CaelumPassiveArgento","CaelumPassiveCaella","CaelumPassiveRonnie","CaelumPassiveRulo",
     "CaelumDiagnosticNonExplosiveShooter","CaelumDiagnosticExplosiveShooter","CaelumScheduledWorker","CaelumHuntPalomo"),
    ("Rulo","Ronnie","Argento","Caella","Palomo"),
)


ROLE_SAMPLES=(("DOID",0),("DOWK",0),("DORN",2),("RSDO",0),("RSDO",1),("RSDO",2),("RSDO",3),
              ("DOMI",10),("DOMI",14),("CAGN",3),("DOMI",18),("DOMI",19),("DOMI",21),("DOMI",25))
ROLE_CARDS=4*len(ROLE_SAMPLES)+2


def cards():
    result=[]
    for i,(_,names) in enumerate(CAST):
        letters = ["AB","ABCD","ACDEFGHIJKL","ABCDEFG"] if i<8 else ["AB","AB","ABCD","AD",*(["ABCD"]*7),"AB"]
        row = [name+letter for name,possible in zip(names.split(),letters,strict=True) for letter in possible]
        if 4<=i<8:
            # Followers inherit this one-tic tool entry from the parent. The running actor restores its own attack bank.
            source=(1,2,3,0)[i-4]
            row.append(CAST[source][1].split()[2]+"E")
        result.append(row)
    return result


def verify_packed_identities(game):
    name="caelum/data/resident_models.modeldef"
    meshes=("argento","caella","ronnie","rulo","prisonerunitario","prisonerfederal","prisonerbestia","prisonertarot","palomo")
    with zipfile.ZipFile(game) as z:
        if f'#include "{name}"' not in z.read("MODELDEF").decode("utf8"):
            raise ValueError("The game has no resident bindings in its normal MODELDEF")
        registrations={}
        for actor,body in re.findall(r"(?im)^Model (\w+)\s*\{([^}]+)\}",z.read(name).decode("utf8")):
            model=re.search(r'(?i)Model 0 "([^"]+)"',body)[1]
            skin=re.search(r'(?i)Skin 0 "([^"]+)"',body)[1]
            for path in (model,skin):
                if "models/caelum/residents/"+path not in z.namelist():raise ValueError(f"Missing {path}")
            for bank,letter,index in re.findall(r"FrameIndex (\w{4}) ([A-Z]) 0 (-?\d+)",body):
                key=(actor,bank+letter)
                if key in registrations:raise ValueError(f"Duplicate body mapping {key}")
                registrations[key]=(model,skin,int(index))
        cases=[(actor,i) for i,(actor,_) in enumerate(CAST)]
        cases+=list(zip(GROUPS[1],(0,1,2,3,0,0,2,8),strict=True))
        cases+=list(zip(("CaelumStandalonePlayer",)*5,(3,2,0,1,8),strict=True))
        count=0
        for actor,identity in cases:
            for picture in cards()[identity]:
                if actor=="CaelumStandalonePlayer" and identity==8 and picture[:4] not in ("PAID","PAWK"):
                    continue
                entry=registrations.get((actor,picture))
                if not entry or entry[:2]!=(meshes[identity]+".md3",meshes[identity]+".png") or entry[2]<0:
                    raise ValueError(f"Wrong identity for {actor}/{picture}: {entry}")
                count+=1
    return count


def arena():
    rows=['namespace="ZDoom";']
    for x,y in ((-1000,-950),(-1000,650),(1000,650),(1000,-950)):
        rows.append(f'vertex {{x={x};y={y};}}')
    rows.append('sector {heightfloor=0;heightceiling=240;lightlevel=240;texturefloor="CMGR02";textureceiling="CMWD01";}')
    for i in range(4):
        rows.extend(['sidedef {sector=0;texturemiddle="CMWD01";}',f'linedef {{v1={i};v2={(i+1)%4};sidefront={i};blocking=true;}}'])
    rows.append('thing {type=1;x=600;y=-650;skill1=true;skill2=true;skill3=true;skill4=true;skill5=true;single=true;}')
    return make_wad("\n".join(rows))


def package(folder, spectator=False):
    output=folder/"resident-review.pk3"
    rows=cards(); count=max(map(len,rows))
    labels=sorted(set(sample[:4] for row in rows for sample in row))
    script=(HERE/"scene.zs").read_text("utf8")
    fixed=[row[i%len(row)] for row in rows for i in range(count)]
    script=script.replace("@CARDS@",",".join(map(json.dumps,fixed))).replace("@MAX@",str(count))
    script=script.replace("@BANKS@",",".join(map(json.dumps,labels))).replace("@BANKCOUNT@",str(len(labels)))
    script=script.replace("@ROLEBANKS@",",".join(json.dumps("Source"+bank) for bank,_ in ROLE_SAMPLES))
    script=script.replace("@ROLEFRAMES@",",".join(str(frame) for _,frame in ROLE_SAMPLES)).replace("@ROLECOUNT@",str(len(ROLE_SAMPLES)))
    texture=[]
    for pair in sorted(set(fixed)):
        for direction in range(1,9):
            texture.append(f'Sprite "{pair}{direction}", 64, 110 {{ Offset 32, 110 Patch "graphics/res978signal.png",0,0 }}')
    marker=io.BytesIO()
    Image.new("RGB",(64,110),(255,0,255)).save(marker,format="PNG")
    with zipfile.ZipFile(output,"w",compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("ZSCRIPT",script);z.writestr("TEXTURES","\n".join(texture))
        z.writestr("graphics/res978signal.png",marker.getvalue())
        z.writestr("MAPINFO",'gameinfo { PlayerClasses="'+("ResidentVisitor978" if spectator else "CaelumStandalonePlayer")+'" EventHandlers="ResidentReview978" StatusBarClass="BaseStatusBar" }\nmap RES978 "Resident review" { nointermission }')
        z.writestr("maps/RES978.wad",arena())
    return output


def native(game,folder,entry,commands,overlays):
    folder.mkdir(parents=True,exist_ok=True)
    cfg=folder/"commands.cfg";ini=folder/"native.ini";log=folder/"engine.log"
    defaults="vid_fullscreen=false\nvid_preferbackend=1\nsnd_mastervolume=0\ni_pauseinbackground=false\nvid_activeinbackground=true\nvid_lowerinbackground=false\nvid_vsync=false\nvid_maxfps=60\n"
    ini.write_text("[GlobalSettings]\n"+defaults,encoding="utf8")
    trace=["snd_mastervolume 0","i_pauseinbackground false","vid_activeinbackground true","vid_lowerinbackground false","screenblocks 12","con_notifytime 0","crosshair 0","r_drawplayersprites false","fov 83"]
    # GZDoom splits long console lines into independent command chains.
    # Link small scripts so that each wait completes before the next card starts.
    chunks=[commands[i:i+20] for i in range(0,len(commands),20)]
    for i,chunk in enumerate(chunks):
        tail=[f"exec step-{i+1}.cfg"] if i+1<len(chunks) else []
        (folder/f"step-{i}.cfg").write_text("; ".join(chunk+tail)+"\n",encoding="utf8")
    cfg.write_text("\n".join(trace)+"\nexec step-0.cfg\n",encoding="utf8")
    cmd=[str(ENGINE),"-nosound","-noautoload","-iwad",str(game),"-file",*map(str,overlays),"-config",str(ini),"-savedir",str(folder),
         "-shotdir",str(folder),"-rngseed","978","-window","-width","1200","-height","675","+logfile",str(log),*entry,"+exec",str(cfg)]
    code=run_private(cmd,folder,log,time.monotonic()+240)
    content=log.read_text("utf8",errors="replace") if log.exists() else ""
    fatal=re.findall(r"(?im)^.*(?:script error|VM execution aborted|execution could not continue|invalid frame index|unknown command|could not find model|failed to open).*$",content)
    if code or fatal:raise RuntimeError(f"{log}\n{code}\n{fatal}\n{content[-1200:]}")
    return content


def capture(game,folder,overlays,calibration,roles_only=False):
    rows=cards(); max_frames=max(map(len,rows)); cmds=["wait 40","netevent resident_stage 0","wait 18","netevent resident_blank","wait 12","screenshot empty.png"]
    cases=[]
    for group,names in enumerate(GROUPS):
        if roles_only and group==1:continue
        cmds.extend([f"netevent resident_stage {group}","wait 18"])
        frames=([0] if (calibration or roles_only) and group!=2 else range(ROLE_CARDS if group==2 else max_frames))
        for i in frames:
            title=f"g{group}-{i:02d}"
            cmds.extend([f"netevent resident_card {i}","wait 5",f"screenshot {title}.png","wait 3"])
            cases.append((group,i,title))
    cmds.extend(["wait 5","quit"])
    native(game,folder,["+map","RES978"],cmds,overlays)
    bg=np.array(Image.open(folder/"empty.png").convert("RGB"),dtype=np.int16)
    h,w=bg.shape[:2]
    return cases,bg


def view_windows(folder):
    calibration=np.array(Image.open(folder/"g0-00.png").convert("RGB"),dtype=np.int16)
    h,w=calibration.shape[:2]
    red,green,blue=np.moveaxis(calibration[int(h*.42):int(h*.58)],-1,0)
    signal=(red>100)&(blue>100)&(green<red//3)&(green<blue//3)
    xs=np.flatnonzero(np.count_nonzero(signal,axis=0)>6)
    clusters=np.split(xs,np.flatnonzero(np.diff(xs)>1)+1)
    if len(clusters)!=9:raise ValueError(f"Expected nine calibration figures, found {len(clusters)}")
    centers=[float(np.mean(c)) for c in clusters]
    spacing=float(np.median(np.diff(centers)))
    return [(int(c-spacing*.48),int(c+spacing*.48)) for c in centers]


def pixels(image,background,group,index,windows):
    h,w=image.shape[:2]
    lo,hi=windows[4 if group==2 else index]
    rect=np.s_[int(h*.34):int(h*.615),lo:hi]
    view=image[rect];red,green,blue=np.moveaxis(view,-1,0)
    missing=(red>100)&(blue>100)&(green<red//3)&(green<blue//3)
    occupied=np.max(np.abs(view-background[rect]),axis=2)>20
    return int(missing.sum()),int(occupied.sum())


def metrics(folder,cases,background,calibrated,windows):
    observed=[];errors=[]
    for group,i,title in cases:
        im=np.array(Image.open(folder/f"{title}.png").convert("RGB"),dtype=np.int16)
        for slot,name in enumerate(GROUPS[group] if group!=2 else [GROUPS[2][min(4,i//len(ROLE_SAMPLES))]]):
            missing,present=pixels(im,background,group,slot,windows)
            observed.append((group,i,name,missing,present))
            if calibrated and (missing>8 or present<18):errors.append((title,name,missing,present))
            if not calibrated and missing<20:errors.append((title,name,missing,present))
    return observed,errors


def check_roles(before,after):
    for directory in (before,after):
        text=(directory/"engine.log").read_text("utf8",errors="replace")
        rows=[(int(i),bank,int(frame)) for i,bank,frame in re.findall(r"RESIDENT978 role (\d+) ([\w?]+) (\d+)",text)]
        if len(rows)!=ROLE_CARDS:raise ValueError(f"Incomplete standalone role test in {directory}")
        for i,bank,frame in rows:
            profile=min(4,i//len(ROLE_SAMPLES))
            actor=(3,2,0,1,8)[profile]
            if bank not in CAST[actor][1].split():raise ValueError(f"Role {profile} drew {bank} in {directory}")
            if profile==4 and bank!=("PAID" if i==ROLE_CARDS-2 else "PAWK"):
                raise ValueError(f"Wrong Palomo movement in {directory}: {bank}")


def events(text):
    return [tuple(r) for r in re.findall(r"RESIDENT978 tic (\d+) (\d+) (\d+) ([\w?]+) (-?\d+) (-?\d+) (\d+) (-?\d+)",text)]


def live(game,folder,overlays):
    cmds=["wait 32","netevent resident_action 0","wait 62","netevent resident_action 1","wait 62",
          "netevent resident_action 2","wait 17","save falling","wait 45","netevent resident_log","wait 8","quit"]
    return events(native(game,folder,["+map","RES978"],cmds,overlays))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game",type=Path,required=True,help="5.18.41 independent game or later combined game")
    parser.add_argument("--candidate",type=Path,help="Optional later independent game with the models installed")
    parser.add_argument("--overlay",type=Path,action="append",default=[],help="Local production overlay over the base game")
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--calibrate-only",action="store_true")
    parser.add_argument("--roles-only",action="store_true",help="Only exercise every third-person standalone identity and state.")
    args=parser.parse_args();out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
    game=args.game.resolve(strict=True);candidate=(args.candidate or args.game).resolve(strict=True)
    if args.candidate and not args.overlay:verify_packed_identities(candidate)
    probe=package(out)
    old=[probe];new=[p.resolve(strict=True) for p in args.overlay]+[probe]
    before=out/"previous"
    cases,bg=capture(game,before,old,True,args.roles_only)
    windows=view_windows(before)
    base,failed=metrics(before,cases,bg,False,windows)
    if failed:raise ValueError(f"Fallback signal failed on the previous game: {failed}")
    if args.roles_only:
        case_dir=out/"candidate"
        cases,bg=capture(candidate,case_dir,new,False,True)
        actual,failed=metrics(case_dir,cases,bg,True,windows)
        check_roles(before,case_dir)
        (out/"roles.json").write_text(json.dumps({"samples":actual,"errors":failed},indent=2)+"\n",encoding="utf8")
        if failed:raise ValueError(f"Incorrect standalone card: {failed[:8]}")
        print(f"All {ROLE_CARDS} standalone poses displayed the native models.");return
    rows=live(game,before/"live",old)
    if not len(rows)>800 or not (before/"live/falling.zds").is_file():raise ValueError("Incomplete previous-game action or save")
    if args.calibrate_only:
        print(f"Calibrated {len(base)} fallback samples; {len(rows)} gameplay records.");return
    case_dir=out/"candidate"
    cases,bg=capture(candidate,case_dir,new,False)
    actual,failed=metrics(case_dir,cases,bg,True,windows)
    (out/"render.json").write_text(json.dumps({"errors":failed,"samples":actual},indent=2)+"\n",encoding="utf8")
    check_roles(before,case_dir)
    current=live(candidate,case_dir/"live",new)
    if rows!=current:raise ValueError("A native attack, emote or death changed timing or effects")
    redo=out/"restored";redo.mkdir(exist_ok=True);shutil.copyfile(before/"live/falling.zds",redo/"falling.zds")
    restored=events(native(candidate,redo,["-loadgame","falling.zds"],["wait 64","netevent resident_log","wait 10","quit"],new))
    expected=[r for r in rows if r[0]=="2" and int(r[1])>25 and int(r[1])<=50]
    if not all(r in restored for r in expected):raise ValueError("Previous-game death save changed after loading")
    tail=[r for r in restored if int(r[1])>50]
    if len(tail)!=9 or any(r[6]!="1" or r[5]!="-1" for r in tail):raise ValueError(f"Incomplete restored corpse set: {tail}")
    if failed:raise ValueError(f"{len(failed)} incorrect rendered samples: {failed[:12]}")
    print(json.dumps({"rendered":len(actual),"native_records":len(rows),"loaded_corpses":len(tail)}))


if __name__=="__main__":
    main()
