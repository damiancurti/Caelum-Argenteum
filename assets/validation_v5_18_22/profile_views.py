"""Measure Vulkan queue-present intervals during native city, countryside and siege views."""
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
import time
import zipfile
from run_layouts import ENGINE,FATAL,ROOT

SOURCE=r'''
class Atlas937View : EventHandler
{
    int Age;
    override void WorldTick()
    {
        Age++;let user=CaelumPlayer(players[0].mo);if(user==null)return;
        if(Age==10)user.bInvulnerable=true;
        if(Age==135 && level.MapName=="MAP03")
        {
            let clock=CaelumWorldClock.Get(user,true);let calendar=CaelumCalendarState.Get(user,true);
            calendar.EnsureCampaign(clock);
            calendar.SetAnchor(clock,CaelumCityWorld.SiegeDay(),CaelumCityData.SIEGE_HOUR*CaelumWorldClock.TicsPerHour()-1,false);
        }
        int start=level.MapName=="MAP03"?3600:220;
        int duration=level.MapName=="MAP03"?3500:350;
        if(Age==start-35)
        {
            if(level.MapName=="MAP03")
            {
                int gate=CaelumBarracasFrontData.GateForLane(0);
                double heading=CaelumBarracasFrontData.GateOutward(gate);
                vector3 point=CaelumBarracasFrontData.GatePoint(gate)-(Cos(heading),Sin(heading),0)*CaelumPortData.ROUTE_RADIUS*2;
                user.SetOrigin(point,false);user.angle=heading;
            }
            else
            {
                let a=ActorIterator.Create(32001).Next();let b=ActorIterator.Create(32002).Next();
                if(a!=null && b!=null){user.SetOrigin(a.Pos+(0,90,0),false);user.angle=user.AngleTo(b);}
            }
            user.FindFloorCeiling();user.SetOrigin((user.Pos.X,user.Pos.Y,user.FloorZ),false);user.Pitch=0;user.Vel=(0,0,0);
        }
        if(Age==start || Age==start+duration)
        {
            let port=CaelumPortSiege.Get();
            Console.Printf("ATLAS937 FRAME_%s tic=%d ms=%.3f attackers=%d defenders=%d",Age==start?"BEGIN":"END",level.time,MSTimeF(),
                port!=null?port.Attackers.Size():0,port!=null?port.Defenders.Size():0);
        }
    }
}'''


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for n in ("game","layer","out"):parser.add_argument(n,type=Path)
    parser.add_argument("--map", dest="maps", action="append", choices=("CAAT15","CAAT35","MAP03"))
    args=parser.parse_args();game=args.game.resolve();layer=args.layer.resolve();out=args.out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    digest=hashlib.sha256((layer/"ca_presentation.dll").read_bytes()).hexdigest()
    probe=out/"views.pk3"
    with zipfile.ZipFile(probe,"w") as z:
        z.writestr("ZSCRIPT",'version "4.14.2"\n'+SOURCE)
        z.writestr("MAPINFO",'gameinfo { AddEventHandlers="Atlas937View" }\n')
    results={}
    for name in args.maps or ("CAAT15","CAAT35","MAP03"):
        folder=out/name;folder.mkdir(exist_ok=True);config=folder/"private.ini";log=folder/"engine.log";trace=folder/"presents.csv"
        config.write_text("[GlobalSettings]\nvid_preferbackend=1\nvid_maxfps=0\nvid_vsync=false\ncl_capfps=false\n"
                          "vid_fullscreen=false\nvid_activeinbackground=true\ni_pauseinbackground=false\nvid_lowerinbackground=false\n"
                          "vid_defwidth=1280\nvid_defheight=720\nwin_w=1296\nwin_h=759\nsnd_mastervolume=0\nuse_mouse=false\n")
        cfg=folder/"stop.cfg";cfg.write_text(f"wait {7180 if name=='MAP03' else 610}; screenshot vista.png; wait 8; quit\n")
        env=os.environ.copy();env.update(VK_LAYER_PATH=str(layer),VK_INSTANCE_LAYERS="VK_LAYER_CA_presentation",CA_PRESENT_TRACE=str(trace))
        cmd=[str(ENGINE),"-nosound","-nomouse","-noautoload","-iwad",str(game),"-file",str(probe),"-rngseed","428",
             "-savedir",str(folder),"-config",str(config),"-window","+map",name,"+logfile",str(log),"+exec",str(cfg)]
        marks={}
        with (folder/"process.log").open("wb") as f:
            process=subprocess.Popen(cmd,cwd=folder,env=env,stdout=f,stderr=f);end=time.monotonic()+480
            while process.poll() is None:
                data=log.read_text("utf8",errors="replace") if log.exists() else ""
                for key in ("BEGIN","END"):
                    if key not in marks and f"ATLAS937 FRAME_{key}" in data:marks[key]=time.perf_counter()*1000
                if time.monotonic()>end or any(x in data for x in FATAL):process.terminate();break
                time.sleep(.035)
            if process.wait()!=0 or len(marks)!=2:raise RuntimeError(f"Missing observation window in {folder}")
        rows=list(csv.DictReader(s for s in trace.read_text().splitlines() if not s.startswith("#")))
        presents=[float(row["EntryQPCms"]) for row in rows if row["Result"]=="0" and marks["BEGIN"]+150<float(row["EntryQPCms"])<marks["END"]-150]
        intervals=sorted(b-a for a,b in zip(presents,presents[1:]) if b>a)
        (folder/"window.json").write_text(json.dumps(marks,indent=2)+"\n")
        if len(intervals)<2:raise ValueError(f"Missing consecutive queue presents for {name}")
        logtext=log.read_text("utf8",errors="replace")
        stamps=re.findall(r"ATLAS937 FRAME_(?:BEGIN|END) tic=(\d+) ms=([\d.]+) attackers=(\d+) defenders=(\d+)",logtext)
        if len(stamps)!=2:raise RuntimeError(name)
        a,b=stamps
        results[name]={"frames":len(intervals),
                       "resolution":re.search(r"Resolution: ([0-9]+ x [0-9]+)",logtext)[1],
                       "simulation_tics":int(b[0])-int(a[0]),
                       "elapsed_ms":round(float(b[1])-float(a[1]),2),
                       "longest_ms":round(max(intervals),2),
                       "mean_fps":round(1000/statistics.mean(intervals),2),
                       "p95_ms":round(intervals[math.ceil(.95*len(intervals))-1],2),"p99_ms":round(intervals[math.ceil(.99*len(intervals))-1],2),
                       "tics_per_second":round((int(b[0])-int(a[0]))*1000/(float(b[1])-float(a[1])),2),
                       "attacker_roster":int(b[2]),"defender_roster":int(b[3]),"layer_sha256":digest}
        (out/"results.json").write_text(json.dumps(results,indent=2)+"\n")


if __name__=="__main__":main()
