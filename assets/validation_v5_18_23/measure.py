"""Repeated native Barracas siege survey at two resolutions. Pass a fresh output directory."""
import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import re
import statistics
import subprocess
import sys
import time
import zipfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"validation_v5_18_22"))
from run_layouts import ENGINE,FATAL

NAMES=["peace_south","front_south","ground_south","far_south","front_east","front_west","deployment"]
MARK=re.compile(r"PERF940 (BEGIN|END) (\d+) (\d+) ([\d.]+) (-?\d+) (\d+) (\d+)")
SIZES=[(1280,720),(1920,1080)]


def digest(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()


def measure(game,layer,folder,width,height,repeat):
    folder.mkdir(parents=True)
    overlay=folder/"survey.pk3"
    with zipfile.ZipFile(overlay,"w") as z:
        z.writestr("ZSCRIPT",'version "4.14.2"\n'+(HERE/"siege.zs").read_text("utf8").replace("ORDER",str(repeat)))
        z.writestr("MAPINFO",'gameinfo { AddEventHandlers="CaelumSiegeSurvey" }')
    ini=folder/"native.ini"
    ini.write_text(f"[GlobalSettings]\nvid_vsync=false\nvid_maxfps=0\ncl_capfps=false\nvid_preferbackend=1\nvid_fullscreen={'true' if height==1080 else 'false'}\nvid_activeinbackground=true\nvid_lowerinbackground=false\ni_pauseinbackground=false\nwin_w={width+16}\nwin_h={height+39}\nvid_defwidth={width}\nvid_defheight={height}\nsnd_mastervolume=0\nuse_mouse=false\n")
    commands=folder/"finish.cfg";commands.write_text("wait 8110; quit\n")
    trace=folder/"presents.csv";log=folder/"engine.log"
    env=os.environ.copy();env.update(VK_LAYER_PATH=str(layer),VK_INSTANCE_LAYERS="VK_LAYER_CA_presentation",CA_PRESENT_TRACE=str(trace))
    args=[str(ENGINE),"-iwad",str(game),"-file",str(overlay),"-noautoload","-nosound","-nomouse","-rngseed","428","-fullscreen" if height==1080 else "-window","-width",str(width),"-height",str(height),
          "-config",str(ini),"-savedir",str(folder),"+map","MAP03","+logfile",str(log),"+exec",str(commands)]
    stamps={}
    with (folder/"process.log").open("wb") as stream:
        proc=subprocess.Popen(args,cwd=folder,env=env,stdout=stream,stderr=stream)
        deadline=time.monotonic()+640
        try:
            while proc.poll() is None:
                text=log.read_text("utf8",errors="replace") if log.exists() else ""
                for mark in MARK.finditer(text):
                    side,view,tic,ms,living,attack,defend=mark.groups()
                    stamps.setdefault((side,int(view)),(time.perf_counter()*1000,int(tic),float(ms),int(living),int(attack),int(defend)))
                if time.monotonic()>deadline or any(f in text for f in FATAL):raise RuntimeError(str(log))
                time.sleep(.025)
            if proc.returncode or len(stamps)!=14:raise RuntimeError(f"Incomplete phase markers in {log}")
        finally:
            if proc.poll() is None:proc.terminate();proc.wait()
    present=[float(r["EntryQPCms"]) for r in csv.DictReader(x for x in trace.read_text().splitlines() if not x.startswith("#")) if r["Result"]=="0"]
    observed=re.search(r"Resolution: (\d+) x (\d+)",text)
    actual=tuple(map(int,observed.groups()))
    if actual!=(width,height):raise RuntimeError(f"Requested {width,height} but observed {actual}")
    result={}
    for view,name in enumerate(NAMES):
        a,b=stamps["BEGIN",view],stamps["END",view]
        times=[t for t in present if a[0]+150<t<b[0]-150]
        intervals=sorted(y-x for x,y in zip(times,times[1:]) if y>x)
        if len(intervals)<5:raise RuntimeError(f"Insufficient observations for {name}")
        result[name]={"frames":len(intervals),"fps":round(1000/statistics.mean(intervals),2),
                      "p50_ms":round(statistics.median(intervals),2),"p95_ms":round(intervals[math.ceil(.95*len(intervals))-1],2),
                      "p99_ms":round(intervals[math.ceil(.99*len(intervals))-1],2),"max_ms":round(intervals[-1],2),
                      "simulation_tics_per_second":round((b[1]-a[1])*1000/(b[2]-a[2]),2),
                      "living_start_end":[a[3],b[3]],"roster_start_end":[a[4:],b[4:]],"elapsed_ms":round(b[2]-a[2],2)}
    (folder/"summary.json").write_text(json.dumps(result,indent=2)+"\n")
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ("game","layer","out"):p.add_argument(arg,type=Path)
    a=p.parse_args();game=a.game.resolve();layer=a.layer.resolve();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    meta={"engine":"GZDoom 4.14.2","renderer":"Vulkan","window_mode":{"1280x720":"window","1920x1080":"fullscreen"},"audio":"disabled","v_sync":False,"game_sha256":digest(game),"layer_sha256":digest(layer/"ca_presentation.dll"),"seed":428,"runs":{}}
    meta["engine_sha256"]=digest(ENGINE)
    meta["survey_sha256"]=digest(HERE/"siege.zs")
    meta["measurement_sha256"]=digest(Path(__file__))
    for repeat in range(3):
        for w,h in (SIZES if repeat%2==0 else reversed(SIZES)):
            key=f"{w}x{h}-r{repeat+1}";folder=out/key
            previous=out/"results.json"
            if previous.exists():
                cached=json.loads(previous.read_bytes())
                for signature in ("game_sha256","layer_sha256","engine_sha256","survey_sha256","measurement_sha256"):
                    if cached.get(signature)!=meta[signature]:
                        raise RuntimeError(f"Existing survey uses a different {signature}")
                meta["runs"].update(cached["runs"])
            if key not in meta["runs"]:
                attempt=folder
                while attempt.exists():attempt=attempt.with_name(attempt.name+"-retry")
                meta["runs"][key]=measure(game,layer,attempt,w,h,repeat)
                previous.write_text(json.dumps(meta,indent=2)+"\n",encoding="utf8")
            print(key,flush=True)


if __name__=="__main__":
    main()
