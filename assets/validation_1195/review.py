"""Check playable social motion in GZDoom on a private Windows desktop (#1195)."""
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

REPORT = re.compile(r'^REPORT body=(\d+) cue=(-?\d+) frame=(-?\d+) me=(\d) hidden=(\d+) actor=(\d+) camera=(\d)', re.M)


def run(package, engine):
    out = ROOT / 'build/social1195' / f'review-{time.time_ns()}'
    out.mkdir(parents=True)
    print(out, flush=True)
    config = out / 'review.ini'
    config.write_text(SETTINGS, encoding='utf8')
    trace = out / 'trace.pk3'
    with zipfile.ZipFile(trace, 'w') as z:
        z.writestr('ZSCRIPT', 'version "4.14"\n' + (HERE/'proof.zs').read_text('utf8'))
        z.writestr('MAPINFO', 'GameInfo { AddEventHandlers="CaelumChapterProof" }')

    def rehearse(name, commands, start):
        log = out / f'{name}.log'
        scenario = out / f'{name}.cfg'
        # A wait in GZDoom defers only the remaining commands on that line.
        scenario.write_text('; '.join(commands.splitlines())+'\n', encoding='utf8')
        args = [str(engine), '-noerrordialog', '-noautoload', '-iwad', str(package),
                '-file', str(trace), '-config', str(config), '-savedir', str(out),
                '-window', '-width', '1280', '-height', '720', '+logfile', str(log),
                '+vid_activeinbackground', 'true', '+i_pauseinbackground', 'false',
                '+vid_lowerinbackground', 'false', '+snd_mastervolume', '0.05',
                '+screenshot_dir', str(out), *start, '+exec', str(scenario)]
        result = run_private(args, out, log, time.monotonic()+240)
        text = log.read_text('utf8', errors='replace')
        if result or 'VM execution aborted' in text or 'FATAL ERROR' in text:
            raise RuntimeError(f'Failed to run {name}. See {log}')
        reports = []
        for values in REPORT.findall(text):
            body, cue, frame, first, hidden, action, portrait = map(int, values)
            # Domingo replaces the training actor. His player pawn stays hidden by the chapter.
            expected = (1, 0, 0, 0) if cue < 0 else (0, 0 if body == 14 else 2, 0, 1)
            if (first, hidden, action, portrait) != expected or (frame < 0) != (cue < 0):
                raise RuntimeError(f'Unexpected player state {values}. See {log}')
            reports.append((body, cue))
        return text, reports

    text, reports = rehearse('gestures', (HERE/'gestures.cfg').read_text('utf8'), ['+map', 'MAP01'])
    if reports != [(1, -1), (1, 23), (1, -1), (5, 8), (8, 12), (2, 25), (2, -1),
                   (2, 26), (2, 27), (2, -1), (14, 24), (14, -1), (13, -1)]:
        raise RuntimeError(f'Unexpected gesture sequence {reports}')
    rows = re.findall(r'^BODY id=(\d+) seated=(\d) checks=\d+ errors=0', text, re.M)
    if rows != [(str(i), str(s)) for i in range(15) for s in (0, 1)]:
        raise RuntimeError(f'Unexpected body and seat coverage {rows}')
    for item in ('TOTAL bodies=15 checks=840 errors=0', 'LINKS greeted=1 rejected=1 played=1 cards=1 walking=1',
                 'DIALOG blocked=1 session=1', 'REPLY cue=2 camera=1', 'CALANUS -', 'Captured menu.png'):
        if item not in text:
            raise RuntimeError(f'Missing {item} from gestures.log')
    print('15 bodies, 840 checks, interactions, cancellation and travel passed', flush=True)
    _, reports = rehearse('reload', 'wait 5;netevent socialproof 3;wait 3;screenshot reloaded.png;'
                          'wait 55;netevent socialproof 3;wait 6;quit', ['-loadgame', 'mid.zds'])
    if reports != [(1, 23), (1, -1)]:
        raise RuntimeError(f'Unexpected celebration after reload {reports}')
    print('Mid-gesture save and camera restoration passed', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package', type=Path)
    parser.add_argument('--engine', type=Path, default=Path('C:/Program Files (x86)/GZDoom/gzdoom.exe'))
    args = parser.parse_args()
    run(args.package.resolve(strict=True), args.engine.resolve(strict=True))
