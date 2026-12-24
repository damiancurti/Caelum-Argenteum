"""Exercise actual city admissions on the #1141 engine inputs, without the old roster override."""
from pathlib import Path
import argparse
import subprocess
import time
import sys
import shutil
import zipfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path[:0]=[str(HERE.parent/'validation_siege_capacity'),str(HERE.parent/'generators')]
from prepare import native,CONFIG


def run(engine,game,output,load=None,travel=False,natural=False):
    if native.active_engines():
        raise RuntimeError('An engine is already running')
    output.mkdir(exist_ok=False,parents=True)
    overlay=output/'probe.pk3'
    paths=subprocess.check_output(['git','diff','--name-only','79d6c1716','--','src'],cwd=ROOT,stderr=subprocess.DEVNULL).decode().splitlines()
    with native.FixtureArchive(overlay,'w') as z:
        for path in sorted(paths):
            assert path.endswith('.zs')
            z.writestr(path[4:],(ROOT/path).read_bytes())
        probe=(HERE/'check.zs').read_text(encoding='utf8')
        if natural:
            probe=probe.replace('if(Age==360 && p.SiegeStarted)','if(false)')
            probe=probe.replace('if(Age==850)','if(false)').replace('if(Age==851)','if(false)')
            probe=probe.replace('if(Age==1200)','if(false)')
        z.writestr('ZSCRIPT',b'version "4.14.2"\n'+probe.encode())
        z.writestr('MAPINFO','gameinfo { AddEventHandlers="CA1143Probe" }')
    (output/'native.ini').write_text(CONFIG,encoding='ascii')
    if load:
        shutil.copyfile(load,output/'prior.zds')
        entry=['-loadgame','prior.zds']
        script='wait 470; quit'
        if travel:
            script='wait 10; changemap CAH000; wait 155; changemap MAP03; wait 620; quit'
    else:
        entry=['+map','MAP03']
        script='wait 1600; quit' if natural else 'wait 760; save capped; wait 34; quit'
    (output/'trial.cfg').write_text(script+'\n',encoding='ascii')
    log=output/'engine.log'
    command=[str(engine),'-iwad',str(game),'-file',str(overlay),'-noautoload','-nomouse',
             '-window','-width','1280','-height','720','-rngseed','428','-config',str(output/'native.ini'),
             '-savedir',str(output),'+logfile',str(log),*entry,'+exec',str(output/'trial.cfg')]
    native.keep_display_on()
    try:
        rc=native.run_private(command,output,log,time.monotonic()+130)
    finally:
        native.release_display()
    text=log.read_text(encoding='utf8',errors='replace')
    print('\n'.join(row for row in text.splitlines() if row.startswith('LIMIT1143 ')))
    assert rc==0 and 'LIMIT1143 ' in text, text[-700:]
    if travel:
        assert 'HUB1143 CAH000' in text and 'LIMIT1143 ' in text.split('HUB1143 CAH000')[-1]


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('engine','game','output'):
        parser.add_argument(name,type=Path)
    parser.add_argument('--natural',action='store_true',help='Keep the original wave clock with no forced casualties')
    args=parser.parse_args()
    base=args.output.resolve()
    if args.natural:
        run(args.engine.resolve(),args.game.resolve(),base/'natural',natural=True)
        sys.exit(0)
    run(args.engine.resolve(),args.game.resolve(),base/'start')
    run(args.engine.resolve(),args.game.resolve(),base/'reload',base/'start/capped.zds')
    run(args.engine.resolve(),args.game.resolve(),base/'travel',base/'start/capped.zds',True)
