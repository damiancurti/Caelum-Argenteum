"""Check all campaign automaton frames on a private GZDoom desktop (#1197)."""
import argparse
from pathlib import Path
import re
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
    out = ROOT / 'build/clock1197' / f'campaign-{time.time_ns()}'
    out.mkdir(parents=True)
    print(out, flush=True)
    config = out / 'review.ini'
    config.write_text(SETTINGS, encoding='utf8')
    trace = out / 'trace.pk3'
    with zipfile.ZipFile(trace, 'w') as z:
        z.writestr('ZSCRIPT', 'version "4.14"\n' + (HERE/'proof.zs').read_text('utf8'))
        z.writestr('MAPINFO', 'GameInfo { AddEventHandlers="CA1197Proof" }\nmap MAROOM "Caelum" { nointermission }')
        with zipfile.ZipFile(ROOT/'build/atelier1186/elenco.pk3') as studio:
            z.writestr('maps/MAROOM.wad', studio.read('maps/MAROOM.wad'))
        if overlay:
            z.write(ROOT/'src/models/caelum/tarot/automaton/automaton.md3',
                    'models/caelum/tarot/automaton/automaton.md3')
            z.write(ROOT/'src/caelum/data/automaton.gldefs', 'GLDEFS')
            for name in ['models/caelum/tarot/automaton/finish.png', 'shaders/chapter/automaton.fp']:
                z.write(ROOT/'src'/name, name)
    commands = ['disableautosave 2','wait 78','event forge_close','r_drawplayersprites 0',
                'crosshair 0','fov 75','show_messages 0','screenblocks 12']
    views = {0: (0, 120), 1: (16, 130), 4: (65, 132), 12: (74, 183), 13: (80, 146),
             16: (0, 135), 19: (90, 145)}
    for i in range(20):
        angle, distance = views.get(i, (0, 130))
        commands.extend([f'netevent forge {i} {angle} {distance}', 'wait 5'])
        if i in views:
            commands.extend([f'screenshot pose{i}.png', 'wait 4'])
    commands.extend(['netevent forge 1 155 145','wait 6','screenshot reverse.png','wait 6','quit'])
    log = out / 'engine.log'
    scenario = out / 'go.cfg'
    scenario.write_text('; '.join(commands)+'\n', encoding='utf8')
    args = [str(engine), '-noerrordialog', '-noautoload', '-iwad', str(package),
            '-file', str(trace), '-config', str(config), '-savedir', str(out),
            '-window', '-width', '1280', '-height', '720', '+logfile', str(log),
            '+vid_activeinbackground', 'true', '+i_pauseinbackground', 'false',
            '+vid_lowerinbackground', 'false', '+snd_mastervolume', '0.05',
            '+screenshot_dir', str(out), '+map', 'MAROOM', '+exec', str(scenario)]
    result = run_private(args, out, log, time.monotonic()+210)
    text = log.read_text('utf8', errors='replace')
    if result or any(i in text for i in ('VM execution aborted', 'FATAL ERROR', 'Script error', 'Unknown command')):
        raise RuntimeError(f'GZDoom failed. See {log}')
    matches = re.findall(r'FORGE frame=(\d+) actual=(\d+)', text)
    if matches != [(str(i),str(i)) for i in [*range(20),1]] or 'EQUIPPED right=1 left=1 dormant=0' not in text:
        raise RuntimeError(f'Check the equipment or state sequence in {log}')
    if not all((out/f'pose{i}.png').is_file() for i in views) or not (out/'reverse.png').is_file():
        raise RuntimeError(f'Missing captures in {out}')
    print('Campaign equipment, 20 forced visual states and 8 captures passed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package', type=Path)
    parser.add_argument('--engine', type=Path, default=Path('C:/Program Files (x86)/GZDoom/gzdoom.exe'))
    parser.add_argument('--overlay', action='store_true', help='Review the working tree mesh before packaging')
    args = parser.parse_args()
    run(args.package.resolve(strict=True), args.engine.resolve(strict=True), args.overlay)
