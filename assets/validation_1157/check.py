"""Check evasion deadlines in an isolated GZDoom session over a local standalone build."""
import argparse
from pathlib import Path
import subprocess
import sys
import time
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "validation_1147"))
from terminal import DEFAULT_ENGINE, DEFAULT_GAME, ROOT, SETTINGS, room


def run(game, engine):
    folder = ROOT / 'build/1157' / str(time.time_ns())
    folder.mkdir(parents=True)
    print(folder, flush=True)
    with zipfile.ZipFile(folder / 'probe.pk3', 'w') as z:
        for path in sorted((ROOT / 'src/caelum').rglob('*.zs')):
            z.write(path, path.relative_to(ROOT / 'src').as_posix())
        z.writestr("maps/MAROOM.wad", room())
        z.writestr('ZSCRIPT', 'version "4.14.2"\n#include "probe.zs"\n')
        z.writestr('MAPINFO', 'gameinfo { AddEventHandlers="CA1157Probe" }\nmap MAROOM "Evasion" { nointermission }\n')
        z.write(HERE / 'probe.zs', 'probe.zs')
    (folder / 'session.ini').write_text(SETTINGS)
    (folder / 'test.cfg').write_text(
        'wait 80; event qa_close; netevent qa_start; wait 12; event qa_close; r_drawplayersprites 0; '
        'crosshair 0; fov 76; show_messages 0; wait 18; screenshot before.png; netevent qa_hit; '
        'wait 8; screenshot middle.png; +attack; +altattack; wait 10; -attack; -altattack; screenshot after.png; wait 8; netevent qa_end; wait 8; quit\n')
    cmd = [str(engine.resolve()), '-noautoload', '-iwad', str(game.resolve()), '-file', 'probe.pk3',
           '-config', 'session.ini', '-savedir', str(folder), '-window', '-width', '1280', '-height', '720',
           '+logfile', 'engine.log', '+map', 'MAROOM', '+exec', 'test.cfg']
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = 0
    with (folder / 'stdout.log').open('wb') as out:
        result = subprocess.run(cmd, cwd=folder, stdout=out, stderr=subprocess.STDOUT, timeout=90, startupinfo=si)
    log = (folder / 'engine.log').read_text(encoding='utf8', errors='replace')
    print('\n'.join(line for line in log.splitlines() if 'PROBE' in line), flush=True)
    assert result.returncode == 0 and 'PROBE PASS' in log and 'PROBE FAIL' not in log, log[-850:]
    assert 'VM execution aborted' not in log and 'Script error' not in log


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--game', type=Path, default=DEFAULT_GAME)
    parser.add_argument('--engine', type=Path, default=DEFAULT_ENGINE)
    args = parser.parse_args()
    run(args.game, args.engine)
