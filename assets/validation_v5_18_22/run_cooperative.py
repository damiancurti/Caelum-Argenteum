"""Observe both real loopback peers and exercise the native atlas vote on each peer."""
import argparse
import json
from pathlib import Path
import socket
import subprocess
import time
import zipfile
from run_layouts import ENGINE,FATAL


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("game",type=Path);parser.add_argument("out",type=Path)
    args=parser.parse_args();out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
    probe=out/"coop.pk3";here=Path(__file__).parent
    with zipfile.ZipFile(probe,"w") as z:
        z.writestr("ZSCRIPT",'version "4.14.2"\n'+(here/"check_sites.zs").read_text("utf8")+'\n'+(here/"cooperative.zs").read_text("utf8"))
        z.writestr("MAPINFO",'gameinfo { AddEventHandlers="Atlas937Cooperative" }\n')
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:s.bind(("127.0.0.1",0));port=s.getsockname()[1]
    procs=[];streams=[];logs=[]
    try:
        for i in range(2):
            folder=out/f"peer{i}";folder.mkdir();config=folder/"private.ini";log=folder/"engine.log"
            config.write_text("[GlobalSettings]\nvid_fullscreen=false\nvid_activeinbackground=true\ni_pauseinbackground=false\nsnd_mastervolume=0\n")
            network=["-host","2","-port",str(port),"-netmode","0","+map","CAAT05"] if i==0 else ["-join",f"127.0.0.1:{port}"]
            cmd=[str(ENGINE),"-nosound","-nomouse","-noautoload","-iwad",str(args.game.resolve()),"-file",str(probe),
                 "-config",str(config),"-savedir",str(folder),"-window","-rngseed","428",*network,"+logfile",str(log)]
            stream=(folder/"process.log").open("wb");streams.append(stream);logs.append(log)
            procs.append(subprocess.Popen(cmd,cwd=folder,stdout=stream,stderr=stream));time.sleep(.4)
        end=time.monotonic()+120
        while time.monotonic()<end:
            text=[l.read_text("utf8",errors="replace") if l.exists() else "" for l in logs]
            if all("ATLAS937 COOP ARRIVED both" in s for s in text):break
            if any(any(k in s for k in (*FATAL,"ATLAS937 COOP FAIL")) for s in text):break
            time.sleep(.25)
    finally:
        for proc in procs:
            if proc.poll() is None:proc.terminate()
            proc.wait(timeout=10)
        for stream in streams:stream.close()
    marks=[[s for s in l.read_text("utf8",errors="replace").splitlines() if "ATLAS937 COOP" in s] if l.exists() else [] for l in logs]
    passed=all(len(s)==3 and all(key in " ".join(s) for key in ("HELD","ACCEPT","ARRIVED")) for s in marks)
    (out/"result.json").write_text(json.dumps({"passed":passed,"peers":marks},indent=2)+"\n")
    if not passed:raise SystemExit(1)


if __name__=="__main__":main()
