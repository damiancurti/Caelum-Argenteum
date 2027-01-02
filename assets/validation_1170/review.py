"""Rehearse #1170 on a private desktop with disposable profiles and assisted transitions."""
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

SIEGE = 'SIEGE engine=0 soldiers=0 reserve=0 pending=0 flee=1 early=0 won=1 count=1 alive=1'
CHECKS = {
    'practice': ('step=3 p=0 score=0', 'step=7 p=0 score=0', SIEGE),
    'quiz': ('step=3 p=0 score=9', 'step=7 p=0 score=9', SIEGE),
    'bypass': ('SEWER exit=1 ace=0 zupay=0 optional=0',
               'HOME guest=1 allowed=1 captain=1 owner=0',
               'LATE battle=1 step=17 guest=0 victory=0',
               'DEFER later=1 complete=0 step=16'),
    'rescue': ('CELLS mask=15 models=15 save=2020 aceAvailable=1',
               'CELLS mask=10 models=10 save=2222 aceAvailable=1',
               'SEWER exit=1 ace=0 zupay=0 optional=1',
               'OUTCOME MAP03 save=2222 complete=1 later=0'),
}


def run(route, package, engine):
    out = ROOT / 'build/prologue1170' / f'{route}-{time.time_ns()}'
    out.mkdir(parents=True)
    print(out, flush=True)
    config = out / 'review.ini'
    config.write_text(SETTINGS, encoding='utf8')
    trace = out / 'trace.pk3'
    log = out / 'engine.log'
    with zipfile.ZipFile(trace, 'w') as z:
        z.writestr('ZSCRIPT', 'version "4.14"\n' + (HERE/'proof.zs').read_text('utf8'))
        z.writestr('MAPINFO', 'GameInfo { AddEventHandlers="CaelumChapterProof" }')
    # GZDoom waits apply to the remaining commands on the same line.
    commands = (HERE / f'{route}.cfg').read_text('utf8').splitlines()
    scenario = out / 'go.cfg'
    scenario.write_text('; '.join(commands)+'\n', encoding='utf8')
    args = [str(engine), '-noerrordialog', '-noautoload', '-iwad', str(package),
            '-file', str(trace), '-config', str(config), '-savedir', str(out),
            '-window', '-width', '1280', '-height', '720', '+logfile', str(log),
            '+vid_activeinbackground', 'true', '+i_pauseinbackground', 'false',
            '+vid_lowerinbackground', 'false', '+snd_mastervolume', '0.05',
            '+screenshot_dir', str(out), '+map', 'MAP01', '+exec', str(scenario)]
    result = run_private(args, out, log, time.monotonic()+240)
    text = log.read_text('utf8', errors='replace')
    if result or 'VM execution aborted' in text or 'FATAL ERROR' in text or 'P1170 CAPRE' not in text:
        raise RuntimeError(f'Failed to run {route}. See {log}')
    checks = list(CHECKS[route])
    if route in ('bypass', 'rescue'):
        checks.extend(('GUIDE 1', 'ESSENCE usable=1 ready=1', 'DOOR 1',
                       'step=21 p=0 score=10', 'PASS canLeave=1 ace=0 zupay=0'))
        if re.search(r'^P1170 CAPRE .* step=3 ', text, re.M):
            raise RuntimeError('Unexpected practice after a perfect quiz')
        if not re.search(r'^P1170 MAP02 .*box=1 deck=1 ', text, re.M):
            raise RuntimeError('Missing Box or deck after travel')
    missing = [item for item in checks if item not in text]
    if missing:
        raise RuntimeError(f'{route} failed, engine result {result}, missing {missing}. See {log}')
    print(f'{route} passed ({len(checks)} checkpoints)', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package', type=Path)
    parser.add_argument('--engine', type=Path, default=Path('C:/Program Files (x86)/GZDoom/gzdoom.exe'))
    parser.add_argument('--route', choices=CHECKS)
    args = parser.parse_args()
    for route in ([args.route] if args.route else CHECKS):
        run(route, args.package.resolve(strict=True), args.engine.resolve(strict=True))
