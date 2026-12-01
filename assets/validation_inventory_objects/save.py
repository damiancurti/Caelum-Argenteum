"""Load a prior native MAP01 save, reopen the Journal and resave the same map."""
from pathlib import Path
import argparse,hashlib,json,shutil,time,zipfile
from check import ENGINE,run_private

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("game",type=Path);a.add_argument("saved",type=Path);a.add_argument("out",type=Path);a.add_argument("--fixture",type=Path)
    opt=a.parse_args();out=opt.out.resolve();out.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(opt.saved,out/"previous.zds")
    with zipfile.ZipFile(opt.saved) as z:before=json.loads(z.read("info.json"))
    ini=out/"save.ini";log=out/"engine.log";cfg=out/"resume.cfg"
    ini.write_text("[GlobalSettings]\nvid_fullscreen=false\nsnd_mastervolume=0\ni_pauseinbackground=false\nvid_activeinbackground=true\nvid_lowerinbackground=false\n")
    cfg.write_text("wait 80; event ca_journal_toggle; wait 10; screenshot loaded-journal.png; wait 4; event ca_journal_toggle; wait 10; save current; wait 15; quit\n")
    cmd=[str(ENGINE),"-nosound","-noautoload","-iwad",str(opt.game.resolve())]
    if opt.fixture:cmd+=["-file",str(opt.fixture.resolve())]
    cmd+=["-config",str(ini),"-savedir",str(out),"-shotdir",str(out),"-window","+logfile",str(log),"-loadgame","previous.zds","+exec",str(cfg)]
    rc=run_private(cmd,out,log,time.monotonic()+95)
    if rc or not (out/"current.zds").is_file():raise RuntimeError(log.read_text(errors="replace")[-1800:])
    with zipfile.ZipFile(out/"current.zds") as z:after=json.loads(z.read("info.json"))
    assert before["Current Map"]==after["Current Map"]=="MAP01"
    print("Loaded and resaved",after["Current Map"],hashlib.sha256(opt.saved.read_bytes()).hexdigest())
if __name__=="__main__":main()
