"""Exercise the actual pipe and the native flying actor, with isolated profiles."""
import argparse
import sys
import time
import subprocess
import json
from pathlib import Path
import zipfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"validation_1147"))
from terminal import DEFAULT_ENGINE, DEFAULT_GAME, ROOT, SETTINGS, room
SRC=ROOT/"src"


def patch(z,existing=True,definitions=b"",textures=""):
    names=set(z.namelist())
    for p in sorted((SRC/'caelum').rglob('*.zs')):
        z.write(p,p.relative_to(SRC).as_posix())
    for path in sorted((SRC/'models/caelum/social').rglob('*.iqm')):
        z.write(path,path.relative_to(SRC).as_posix())
        names.add(path.relative_to(SRC).as_posix())
    for name in json.loads((HERE/"bodies.json").read_bytes()):
        if name not in names and name.endswith('.iqm') and "/held/" not in name:
            z.write(SRC/name,name)
    for name in ['LANGUAGE','models/caelum/folktales/pipe.md3','models/caelum/social/pipe.iqm',
                 'models/caelum/social/motion.iqm','graphics/caelum/icons/pipe_view.png','graphics/caelum/icons/pipe.png',
                 'models/caelum/folktales/workshop.png']:
        if name not in names and (SRC/name).exists():
            z.write(SRC/name,name)
    z.writestr('TEXTURES',textures+(SRC/'TEXTURES').read_text('utf8').splitlines()[-1]+'\n')
    model=(SRC/'caelum/data/pipe.modeldef').read_bytes()+(SRC/'caelum/data/social.modeldef').read_bytes()
    if not existing:
        model+=(SRC/'caelum/data/folktales.modeldef').read_bytes()+(SRC/'caelum/data/folktales_painted.modeldef').read_bytes()
        for p in sorted((SRC/'models/caelum/folktales').glob('f*.md3')):
            z.write(p,p.relative_to(SRC).as_posix())
    z.writestr('MODELDEF',model+definitions)
    lights=(SRC/'caelum/data/live_materials.gldefs').read_text('utf8').split('object CaelumBestiary051')[-1]
    z.writestr('GLDEFS','object '+('CAFolkBody51' if existing else 'CaelumBestiary051')+lights)


def run(level,game=None,chase=False):
    folder=ROOT/'build/1155'/str(time.time_ns())
    folder.mkdir(parents=True)
    print(folder,flush=True)
    with zipfile.ZipFile(folder/'probe.pk3','w') as z:
        if game is None:
            patch(z,False)
        z.writestr("maps/MAROOM.wad",room())
        z.writestr('ZSCRIPT','version "4.14.2"\n#include "probe.zs"\n')
        z.writestr('MAPINFO','gameinfo { AddEventHandlers="CA1155Probe" }\nmap MAROOM "Vuelo" { nointermission }\n')
        z.write(HERE/'probe.zs','probe.zs')
    (folder/'session.ini').write_text(SETTINGS)
    cycle='netevent qa_pipe; wait 60; screenshot draw.png; wait 80; netevent qa_reload; netevent qa_pipe; wait 57; screenshot eyes.png; wait 12' if level=='MAP01' else 'wait 39; screenshot flight.png; wait 70'
    if chase and level=="MAROOM":
        cycle="wait 100; screenshot flight.png; wait 370"
    (folder/'test.cfg').write_text(f'wait 80; event qa_close; netevent qa_start {int(chase)}; wait 12; event qa_close; r_drawplayersprites 0; crosshair 0; fov 76; show_messages 0; '+cycle+'; netevent qa_end; wait 6; quit\n')
    cmd=[str(DEFAULT_ENGINE),'-noautoload','-nosound','-iwad',str(game or DEFAULT_GAME),'-file',str(folder/'probe.pk3'),'-config',str(folder/'session.ini'),'-savedir',str(folder),'-window','-width','1280','-height','720','+logfile',str(folder/'engine.log'),'+map',level,'+exec',str(folder/'test.cfg')]
    si=subprocess.STARTUPINFO()
    si.dwFlags|=subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow=0
    with (folder/'stdout.log').open('wb') as out:
        r=subprocess.run(cmd,cwd=folder,stdout=out,stderr=subprocess.STDOUT,timeout=85,startupinfo=si)
    log=(folder/'engine.log').read_text(encoding='utf8',errors='replace')
    print('\n'.join(line for line in log.splitlines() if 'PROBE' in line),flush=True)
    assert r.returncode==0, log[-610:]
    if game is not None:
        issues=[s for s in log.splitlines() if any(k in s.lower() for k in
                ("script warning","unknown patch","has no frames","script error","vm execution aborted"))]
        assert not issues,issues[:6]
    if level=="MAP01":
        assert "PROBE revision 3" in log and "PROBE migrated 3" in log and (folder/"eyes.png").exists()
        assert log.count("PROBE pipe 1 weight 0.050 cue 126")==2 and 'PROBE total 1' in log
    else:
        assert 'PROBE over 1' in log and 'PROBE air 1 gravity 1 land 0' in log


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--chase',action="store_true",help="Let the campaign AI chase across a row of barriers.")
    parser.add_argument('--game',type=Path,help="Use a freshly built IPK3 without the development overlay.")
    parser.add_argument('levels',nargs='*')
    args=parser.parse_args()
    if args.game:
        for archive in (args.game,args.game.parent/"caelum_art.pk3",args.game.parent/"caelum_appearance.pk3"):
            assert archive.stat().st_size<2**31,archive
    for key in args.levels or ['MAP01','MAROOM']:
        run(key,args.game.resolve(strict=True) if args.game else None,args.chase)
