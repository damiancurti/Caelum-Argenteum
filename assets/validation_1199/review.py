"""Inspect the chapter's Palomo at the actual estate with a disposable character (#1199)."""
import argparse
from pathlib import Path
import sys
import time
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'assets/validation_urban_door_visibility'))
from check_street_views import run_private

SETTINGS = """[GlobalSettings]
vid_preferbackend=1
r_models=true
vid_fullscreen=false
vid_activeinbackground=true
i_pauseinbackground=false
vid_lowerinbackground=false
snd_mastervolume=0.05
snd_musicvolume=0.05
vid_maxfps=60
language=es
show_messages=false
use_mouse=false
"""


def run(package, engine, overlay):
    out = ROOT / 'build/palomo1199' / f'campaign-{time.time_ns()}'
    out.mkdir(parents=True)
    print(out, flush=True)
    config = out / 'review.ini'
    config.write_text(SETTINGS, encoding='utf8')
    trace = out / 'trace.pk3'
    with zipfile.ZipFile(trace, 'w') as z:
        sources = [HERE.parent/'validation_1170/proof.zs', HERE/'proof.zs']
        z.writestr('ZSCRIPT', 'version "4.14"\n'+'\n'.join(p.read_text('utf8') for p in sources))
        z.writestr('MAPINFO', 'GameInfo { AddEventHandlers="CaelumChapterProof", "CaelumPalomoProof" }')
        if overlay:
            for name in ['models/caelum/chapter/Palomo.iqm','shaders/chapter/Palomo.fp']:
                z.write(ROOT/'src'/name, name)
    commands = ['disableautosave 2','wait 118','netevent probe 19','wait 78',
                'r_drawplayersprites 0','crosshair 0','fov 70','show_messages 0','screenblocks 12']
    for angle in [0,55,160]:
        commands.extend([f'netevent tailor 1 {angle} 124','wait 15',f'screenshot palomo{angle}.png','wait 7'])
    commands.extend(['netevent tailor 0','wait 5','netevent probe 11','wait 8','+use','wait 5','-use',
                     'wait 14','screenshot greeting.png','wait 5','netevent tailor 0','wait 6','quit'])
    log = out / 'engine.log'
    scenario = out / 'go.cfg'
    scenario.write_text('; '.join(commands)+'\n', encoding='utf8')
    args = [str(engine), '-noerrordialog', '-noautoload', '-iwad', str(package),
            '-file', str(trace), '-config', str(config), '-savedir', str(out),
            '-window', '-width', '1280', '-height', '720', '+logfile', str(log),
            '+vid_activeinbackground', 'true', '+i_pauseinbackground', 'false',
            '+vid_lowerinbackground', 'false', '+snd_mastervolume', '0.05',
            '+screenshot_dir', str(out), '+map', 'MAP01', '+exec', str(scenario)]
    result = run_private(args, out, log, time.monotonic()+210)
    text = log.read_text('utf8', errors='replace')
    if result or any(i in text for i in ('VM execution aborted', 'FATAL ERROR', 'Script error', 'Unknown command')):
        raise RuntimeError(f'GZDoom failed. See {log}')
    if text.count("PALOMO model=1 step=19") < 3 or 'PALOMO model=1 step=20' not in text:
        raise RuntimeError(f'Check Palomo and the chapter transition in {log}')
    if not all((out/name).is_file() for name in ['palomo0.png','palomo55.png','palomo160.png','greeting.png']):
        raise RuntimeError(f'Missing captures in {out}')
    print('Chapter Palomo, three views and the in-game epilogue opening passed')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package', type=Path)
    parser.add_argument('--engine', type=Path, default=Path('C:/Program Files (x86)/GZDoom/gzdoom.exe'))
    parser.add_argument('--overlay', action='store_true', help='Review the working tree mesh before packaging')
    args = parser.parse_args()
    run(args.package.resolve(strict=True), args.engine.resolve(strict=True), args.overlay)
