"""Inspect modular action silhouettes in a silent native review room."""
import argparse
from pathlib import Path
import re
import subprocess
import sys
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent/'validation_v5_18_13'))
from check_slam import stage_wad

def main():
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('--game',required=True,type=Path)
    args.add_argument('--overlay',type=Path,action='append',default=[])
    args.add_argument('--output',type=Path,default=ROOT/'build/gestos')
    args.add_argument('--check',action='store_true')
    args.add_argument("--software", action="store_true", help="Inspect the original eight-view body fallback.")
    opt=args.parse_args()
    folder=opt.output.resolve();folder.mkdir(exist_ok=True,parents=True)
    fixture=folder/'sala.pk3'
    with ZipFile(fixture,'w') as z:
        z.write(HERE/'review.zs','ZSCRIPT')
        z.writestr('MAPINFO','gameinfo { PlayerClasses = "CaelumPlayer" EventHandlers = "ActionReview" }\nmap GESTOS "Gestos del personaje" { nointermission }\n')
        z.writestr('maps/GESTOS.wad',stage_wad('CXADOQUI','CXTABMUE','CXCHAFAB'))
    cfg=['snd_mastervolume 0','i_pauseinbackground false','vid_activeinbackground true','vid_lowerinbackground false','vid_maxfps 60','screenblocks 12','crosshair 0','show_messages false',
         'bind pgdn "netevent gesture_next 1"','bind pgup "netevent gesture_next -1"',
         'bind f2 "netevent gesture_form -1"','bind f3 "netevent gesture_form 1"',
         'bind leftarrow "netevent gesture_turn -1"','bind rightarrow "netevent gesture_turn 1"',
         'bind v "netevent gesture_view"','bind h "netevent gesture_hold"','bind 0 "netevent gesture_idle"']
    if opt.check:
        cfg+=['wait 120','netevent gesture_hold','wait 5']
        for i in range(12):
            cfg += [f'netevent gesture_select {i}','wait 12',f'screenshot gesto{i:02}.png','wait 3']
        cfg+=['netevent gesture_idle','wait 8','screenshot reposo.png','wait 3','netevent gesture_rules','wait 6','quit']
    if opt.check:
        cfg=cfg[:-1]
        extra=["netevent gesture_select 7", "wait 4", "netevent gesture_view", "wait 40",
               "screenshot tarot-hand.png", "wait 3", "netevent gesture_view", "wait 4"]
        for form in range(1,14):
            extra+=["netevent gesture_form 1", "wait 12"]
        extra+=["wait 35", "quit"]
        (folder/"formas.cfg").write_text("; ".join(extra)+"\n",encoding="ascii")
        cfg+=["exec formas.cfg"]
    (folder/'gestos.cfg').write_text('; '.join(cfg)+'\n',encoding='ascii')
    cmd=[r'C:\Program Files (x86)\GZDoom\gzdoom.exe','-nosound','-noautoload','-iwad',str(opt.game.resolve()),'-file']
    cmd.extend(str(item.resolve()) for item in opt.overlay)
    cmd += [str(fixture),'-config',str(folder/'review.ini'),'-savedir',str(folder),'-window','-width','1280','-height','720','+logfile',str(folder/'motor.log'),'+map','GESTOS','+exec',str(folder/'gestos.cfg')]
    if opt.software:cmd+=["+vid_rendermode","0"]
    print('RePág / AvPág: gesto. F2 / F3: personaje. Flechas: girar. H: mantener el gesto. V: cambiar vista. 0: reposo.',flush=True)
    with (folder/"console.log").open("wb") as console:
        result=subprocess.run(cmd,cwd=folder,stdout=console,stderr=console,timeout=110 if opt.check else None)
    (folder/"exit-code.txt").write_text(str(result.returncode))
    if opt.check:
        log=(folder/'motor.log').read_text('utf8',errors='replace')
        bad=re.findall(r'(?im)^.*(?:script error|execution could not continue|unknown identifier|VM execution aborted|model not found|invalid frame index|not flagged for use|unknown texture).*$',log)
        assert not bad,bad[:8]
        rows=[tuple(map(int,row)) for row in re.findall(r'GESTURE clip=(\d+) form=0 sample=(-?\d+) bank=(\d+)',log)]
        assert all((i,i*5+2,1) in rows for i in range(12)),rows
        assert (11,-1,0) in rows,rows
        assert 'GESTURE rules stun=8 seal=6 reload=11 class=5,4 draw=10 rejected=1 idle=-1 race=1:2 card=7' in log
        assert {int(x) for x in re.findall(r'GESTURE clip=7 form=(\d+) sample=37 bank=1',log)}==set(range(14))
        assert (folder/"tarot-hand.png").is_file()
        assert all((folder/f'gesto{i:02}.png').is_file() for i in range(12))
        print('All twelve gestures and the return to rest used their expected native sprite and frame.')
    return result.returncode
if __name__=='__main__':
    sys.exit(main())
