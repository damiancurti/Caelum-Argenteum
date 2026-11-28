"""Run native atlas checks with a private config, save directory and muted audio."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import time
import zipfile

ROOT=Path(__file__).resolve().parents[2]
ENGINE=Path(os.environ.get("GZDOOM_EXE",r"C:\Program Files (x86)\GZDoom\gzdoom.exe"))
FATAL=("Script error","Execution could not continue","VM execution aborted","DIED WITH FATAL ERROR","Bad VM function","Unable to open WAD","Unable to find IWADINFO")


def run(game,folder,entry,commands,probes=(),timeout=180,until=None,env=None):
    folder.mkdir(parents=True,exist_ok=True)
    cfg=folder/"commands.cfg"
    cfg.write_text("snd_mastervolume 0\ni_pauseinbackground false\nvid_activeinbackground true\n"+commands+"\n",encoding="utf8")
    config=folder/"private.ini"
    config.write_text("[GlobalSettings]\nsnd_mastervolume=0\nvid_fullscreen=false\nvid_preferbackend=1\n"
                      "i_pauseinbackground=false\nvid_activeinbackground=true\nvid_maxfps=60\nlanguage=es\n",encoding="utf8")
    log=folder/"engine.log"
    args=[str(ENGINE),"-noautoload","-nosound","-iwad",str(game)]
    if probes:args+=["-file",*map(str,probes)]
    args+=["-config",str(config),"-savedir",str(folder),"-window","-width","960","-height","540",
           "+logfile",str(log),*entry,"+exec",str(cfg)]
    with (folder/"process.log").open("wb") as stdout:
        process=subprocess.Popen(args,cwd=folder,stdout=stdout,stderr=stdout,env=env)
        observed=False
        end=time.monotonic()+timeout
        while process.poll() is None:
            current=log.read_text("utf8",errors="replace") if log.exists() else ""
            observed=bool(until and until in current)
            if observed or time.monotonic()>end or any(s in current for s in FATAL):
                process.terminate()
                break
            time.sleep(.25)
        code=process.wait(timeout=20)
    text=log.read_text("utf8",errors="replace") if log.exists() else ""
    if (code and not observed) or (until and until not in text) or any(x in text for x in FATAL):raise RuntimeError(f"Engine failed in {folder}, exit {code}\n{text[-2500:]}")
    return text


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game",type=Path);parser.add_argument("out",type=Path)
    parser.add_argument("--map",default="CAAT05")
    parser.add_argument("--probe",action="append",type=Path,default=[])
    parser.add_argument("--commands",default="wait 60; screenshot view.png; wait 5; quit")
    parser.add_argument("--timeout",type=int,default=180)
    args=parser.parse_args();out=args.out.resolve()
    try:
        log=run(args.game.resolve(),out,["+map",args.map],args.commands,[p.resolve() for p in args.probe],args.timeout)
        result={"passed":True,"evidence":[s for s in log.splitlines() if "ATLAS937" in s]}
    except Exception as exc:
        result={"passed":False,"error":str(exc)}
    (out/"result.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    if not result["passed"]:raise SystemExit(1)


if __name__=="__main__":main()
