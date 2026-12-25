"""Launch or verify the #1147 two-posture rehearsal against a local standalone game."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import time
import zipfile

import poses as sheet
from models import PRIVATE, ROOT, figures, furniture
from motion import build_bank

sys.path.insert(0,str(ROOT))
from assets.validation_1117.terminal import ENGINE, room

INSTALL = ROOT / "build/approval120/upgrade"
DEFAULT_ENGINE = INSTALL / "Motor/gzdoom.exe"
DEFAULT_GAME = INSTALL / "Juego/caelum_argenteum.ipk3"
CUES = list(sheet.CLIPS)
SETTINGS = """[GlobalSettings]
vid_fullscreen=false
vid_preferbackend=1
vid_activeinbackground=true
i_pauseinbackground=false
vid_lowerinbackground=false
snd_mastervolume=0.05
snd_musicvolume=0
vid_maxfps=60
language=es
show_messages=false
"""
PROBE = """
        if(e.Name=='soc_probe')
        {
            frozen=true;
            opening=false;
            selected=bodyCue=e.Args[0];
            headCue=headAge=0;
            bodyAge=LengthOf(bodyCue)*e.Args[1]/100;
            zoom=e.Args[2];
            Place();
        }
        if(e.Name=='soc_log') Console.Printf("SOCIAL STATE %d %d %d %d %d %d",
            look,bodyCue,bodyAge,headCue,headAge,int(standing.hasCards));
"""


def fixture(check):
    bank,half,rows = build_bank()
    files = {PRIVATE+"motion.iqm":bank}
    names,slots,costumes,seat,cards = figures(files)
    files[PRIVATE+"counter.iqm"] = furniture(sheet.COUNTER)
    slots += 1
    model = ['Model CASocialFigure {',f'Path "{PRIVATE[:-1]}"',
             'CorrectPixelStretch ModelsAreAttachments DontCullBackFaces NoInterpolation']
    model.extend(f'Model {i} "players/b0_shirt.iqm"' for i in range(slots))
    model.append('Animation 0 "motion.iqm"')
    model.extend(f"FrameIndex QX00 A {i} 0" for i in range(1,slots))
    labels = []
    for frame in range(half*2):
        index,letter = divmod(frame,26)
        assert index<512
        sprite = f"Q{'XY'[index//256]}{index%256:02X}"
        if not letter:
            labels.append(f"Bank{index}: {sprite} A -1; Stop;")
        model.append(f"FrameIndex {sprite} {chr(65+letter)} 0 {frame}")
    model.append("}")
    by_cue = dict(zip([name for name in CUES if sheet.CLIPS[name][3]],rows,strict=True))
    for name,samples in (("yes",sheet.NOD),("no",sheet.SHAKE)):
        assert len(samples)-1==sheet.CLIPS[name][1]//sheet.STRIDE and samples[0]==samples[-1]==0
        assert min(samples)>=0 and max(samples)<len(sheet.HEAD)
        by_cue[name] = (0,len(sheet.HEAD),len(samples)-1)
    offsets,widths,steps = zip(*(by_cue[name] for name in CUES))
    tokens = dict(SLAM=CUES.index("slam"),COUNTER=slots-1,BANKS="\n".join(labels),COSTUME=costumes,SEAT=seat,CARDS=cards,
                  LOOKS=len(names),LAST=len(CUES)-1,FOLD=CUES.index("cross"),YES=CUES.index("yes"),
                  NO=CUES.index("no"),DECK=CUES.index("cards"),STRIDE=sheet.STRIDE,
                  STEPS=steps,WIDTHS=widths,OFFSETS=offsets,NOD=sheet.NOD,SHAKE=sheet.SHAKE,HALF=half,
                  DISTANCES=sheet.DISTANCES,CENTERS=sheet.CENTERS,RISE=sheet.RISE,NAMES=names,
                  KEYS=["",*sheet.SHORTCUTS.upper()],LABELS=[sheet.CLIPS[name][0] for name in CUES],CHECKS=PROBE if check else "")
    script = Path(__file__).with_name("room.zs").read_text(encoding="utf8")
    for token,value in tokens.items():
        if isinstance(value,(tuple,list)):
            value = ",".join(json.dumps(v,ensure_ascii=False) for v in value)
        script = script.replace("@"+token+"@",str(value))
    assert "@" not in script
    stage = room().replace(b"lightlevel=208",b"lightlevel=240")
    for tile in (b"CMIN01",b"CMST01",b"CMST02"):
        stage = stage.replace(tile,b"CASTAG")
    files.update({
        "ZSCRIPT":'version "4.14.2"\n#include "room.zs"\n',
        "room.zs":script, "MODELDEF":"\n".join(model)+"\n",
        "MAPINFO":'gameinfo { AddEventHandlers="CASocialRoom" }\nmap MAROOM "Gestos" { nointermission }\n',
        "maps/MAROOM.wad":stage,
        "TEXTURES":'Texture "CASTAG", 128, 128 { Patch "graphics/caelum/textures/mansion/CMIN01.png", 0, 0 { Blend "20303B", 0.89 } }\n',
    })
    print(f"{len(names)} appearances / {2*half} samples",flush=True)
    return files,len(names)


def pack(path,check):
    files,count = fixture(check)
    with zipfile.ZipFile(path,"w") as archive:
        for name,data in sorted(files.items()):
            archive.writestr(zipfile.ZipInfo(name),data)
    return count


def commands(check,count):
    cfg = ["wait 75","event soc_close","netevent soc_setup","wait 10","event soc_close",
           "r_drawplayersprites 0","crosshair 0","fov 90","show_messages 0"]
    keys = {"uparrow":"model -1","downarrow":"model 1","leftarrow":"turn -1","rightarrow":"turn 1",
            "a":"next -1","d":"next 1","r":"repeat","b":"cross","space":"pause","f":"step",
            "enter":"zoom","home":"reset"}
    keys.update({"s":"play "+str(CUES.index("yes")),"n":"play "+str(CUES.index("no")),"i":"guide"})
    for key,name in zip(sheet.SHORTCUTS,CUES[1:],strict=True):
        assert key not in keys
        keys[key] = "solo "+str(CUES.index(name))
    cfg.extend(f'bind {key} "netevent soc_{value}"' for key,value in keys.items())
    shots = []
    def snap(name):
        shots.append(name+".png")
        cfg.extend(["wait 5","screenshot "+shots[-1],"wait 2"])
    if check:
        snap("start")
        cfg.append("netevent soc_guide")
        snap("guide")
        cfg.append("netevent soc_guide")
        # Navigate from the folded preview to the two standalone head clips.
        cfg.extend(["netevent soc_solo 1","wait 38","netevent soc_next 1","wait 32"])
        for posture in ("free","cross"):
            if posture=="cross":
                cfg.extend(["netevent soc_cross","wait 38"])
            for name in ("yes","no"):
                if posture=="cross":
                    cfg.append(f"netevent soc_play {CUES.index(name)}")
                elif name=="no":
                    cfg.append(f"netevent soc_solo {CUES.index(name)}")
                delay = 10 if name=="yes" else 4
                cfg.extend([f"wait {delay}","netevent soc_log"])
                snap(posture+"_"+name)
                cfg.extend(["wait 32","netevent soc_log"])
        # Opening the arms neither restarts the shake nor changes replay.
        cfg.extend(["netevent soc_repeat","wait 8","netevent soc_log","netevent soc_cross",
                    "wait 10","netevent soc_log","wait 30","netevent soc_log",
                    "netevent soc_repeat","wait 8","netevent soc_log","wait 32"])
        for name in CUES:
            if name in ("yes","no"):
                continue
            percent = {"cross":100,"wave":42,"laugh":48,"grief":43,"shock":23,"cards":49,"calm":28,"cough":37,"kiss":38,"clap":49}.get(name,50)
            cfg.append(f"netevent soc_probe {CUES.index(name)} {percent} 1")
            snap(name)
        cfg.extend(["netevent soc_turn 5","netevent soc_probe 13 50 1"])
        snap("side")
        for code,phase in ((7,50),(1,100),(9,61),(10,43),(12,49),(14,50),(15,50),(16,51),(17,28),(18,40),(19,37),(20,50),(21,50),(22,70),(23,50),(24,49)):
            cfg.append(f"netevent soc_probe {code} {phase} 1")
            snap(f"side{code}")
        cfg.extend(["netevent soc_turn -5","netevent soc_probe 1 100 0"])
        for i in range(1,count):
            cfg.append("netevent soc_model 1")
            snap(f"look{i}")
            if i in (1,2,4,5,11,17):
                for code in (13,9,16,19,20):
                    cfg.append(f"netevent soc_probe {code} 44 2")
                    snap(f"contact{i}_{code}")
                cfg.append("netevent soc_probe 1 100 0")
        cfg.extend(["netevent soc_model 1","netevent soc_play 12","wait 90","netevent soc_log",
                    "wait 80","netevent soc_log","wait 15","netevent soc_log",
                    "netevent soc_play 11","wait 30","netevent soc_play 2","wait 14","netevent soc_log",
                    "wait 38","netevent soc_log","netevent soc_play 18","wait 35","netevent soc_log",
                    "netevent soc_pause","wait 15","netevent soc_log","netevent soc_step","wait 5","netevent soc_log",
                    "netevent soc_repeat","wait 135","netevent soc_log"])
        for name in ("cough","sneeze"):
            cfg.extend([f"netevent soc_solo {CUES.index(name)}","wait 30","netevent soc_log",
                        f"wait {sheet.CLIPS[name][1]}","netevent soc_log"])
        cfg.extend(["wait 4","quit"])
    else:
        cfg.extend(["wait 20","screenshot preview.png"])
    # GZDoom splits long config lines at its input buffer boundary, which
    # would start two independent wait chains. Keep each continuation short.
    return cfg,shots


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game",type=Path,default=DEFAULT_GAME)
    parser.add_argument("--engine",type=Path,default=DEFAULT_ENGINE if DEFAULT_ENGINE.exists() else ENGINE)
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--build-only",action="store_true")
    args = parser.parse_args()
    out = ROOT/"build/1147"/str(time.time_ns())
    out.mkdir(parents=True)
    print(out,flush=True)
    count = pack(out/"room.pk3",args.check)
    if args.build_only:
        return
    cfg,shots = commands(args.check,count)
    filename = "start.cfg"
    for i in range(0,len(cfg),60):
        batch = cfg[i:i+60]
        nextfile = f"next{i}.cfg"
        if i+60<len(cfg):
            batch.append(f"exec {nextfile}")
        (out/filename).write_text("; ".join(batch)+"\n")
        filename = nextfile
    (out/"session.ini").write_text(SETTINGS)
    cmd = [str(args.engine.resolve(strict=True)),"-nosound","-noautoload","-iwad",str(args.game.resolve(strict=True)),
           "-file",str(out/"room.pk3"),"-config",str(out/"session.ini"),"-savedir",str(out),
           "-window","-width","1280","-height","720","+logfile",str(out/"engine.log"),
           "+map","MAROOM","+exec",str(out/"start.cfg")]
    startup = subprocess.STARTUPINFO()
    if args.check:
        startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = 0
    with (out/"output.log").open("wb") as log:
        proc = subprocess.Popen(cmd,cwd=out,stdout=log,stderr=subprocess.STDOUT,startupinfo=startup)
        print("GZDoom",proc.pid,flush=True)
        try:
            code = proc.wait(timeout=110 if args.check else None)
        except subprocess.TimeoutExpired:
            proc.terminate()
            raise
    if code:
        raise SystemExit(f"Engine error {code}. See {out}")
    if args.check:
        log = (out/"engine.log").read_text(encoding="utf8",errors="replace")
        assert all((out/shot).is_file() for shot in shots)
        assert log.count("SOCIAL MODEL")==count+1 and log.count("SOCIAL READY")==1
        states = iter([list(map(int,line.split()[2:])) for line in log.splitlines() if line.startswith("SOCIAL STATE ")])
        for posture in ("rest","cross"):
            body = [CUES.index(posture),sheet.CLIPS[posture][1]//sheet.STRIDE]
            for head in ("yes","no"):
                active,done = next(states),next(states)
                assert active[1:3]==done[1:3]==body
                assert active[3]==CUES.index(head) and active[4]>0 and done[3:5]==[0,0]
        before,during,rest,replay = (next(states) for _ in range(4))
        assert before[3]==during[3]==replay[3]==CUES.index("no")
        assert 0<during[2]<before[2] and during[4]>before[4]
        assert rest[1:5]==[0]*4 and replay[1:3]==[0,0]
        assert next(states)[-1]==1
        assert next(states)==next(states)==[0,CUES.index("cards"),sheet.LONG//sheet.STRIDE,0,0,0]
        talk,after = next(states),next(states)
        assert talk[1:4:2]==[CUES.index("talk"),CUES.index("yes")]
        assert after[2]>talk[2] and after[3]==0
        paused,still,step = next(states),next(states),next(states)
        assert paused==still and step[2]==still[2]+1
        assert next(states)[1:3]==[CUES.index("nape"),sheet.LONG//sheet.STRIDE]
        for name in ("cough","sneeze"):
            mid,end = next(states),next(states)
            assert mid[1]==end[1]==CUES.index(name)
            assert 0<mid[2]<end[2]==sheet.CLIPS[name][1]//sheet.STRIDE
        assert next(states,None) is None
        print(f"PASS {count} appearances / {len(shots)} views")


if __name__=="__main__":
    main()
