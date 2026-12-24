"""Run two GZDoom clients on the #940-style private desktop with the #937 loopback setup."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import json
import re
import socket
import time
from run import CONFIG, native, HERE


def check(engine,game,previous,out):
    if native.active_engines():
        raise RuntimeError('An engine is already running')
    out.mkdir(exist_ok=False,parents=True)
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
        sock.bind(('127.0.0.1',0))
        port=sock.getsockname()[1]
    futures=[]
    native.keep_display_on()
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            for i in range(2):
                folder=out/f'peer{i}'
                folder.mkdir()
                log=folder/'engine.log'
                ini=folder/'native.ini'
                ini.write_text(CONFIG,encoding='ascii')
                cfg=folder/'trial.cfg'
                cfg.write_text('wait 1110; quit\n',encoding='ascii')
                network=(['-host','2','-port',str(port),'-netmode','0','+map','MAP03'] if not i
                         else ['-join',f'127.0.0.1:{port}'])
                cmd=[str(engine),'-iwad',str(game),'-file',str(previous/'probe.pk3'),
                     '-nomouse','-noautoload','-window','-width','1280','-height','720',
                     '-config',str(ini),'-savedir',str(folder),'-rngseed','428',*network,
                     '+logfile',str(log),'+exec',str(cfg)]
                futures.append(pool.submit(native.run_private,cmd,folder,log,time.monotonic()+125))
                time.sleep(0.5)
            codes=[f.result() for f in futures]
    finally:
        native.release_display()
    results=[]
    for i in range(2):
        log=(out/f'peer{i}'/'engine.log').read_text(encoding='utf8',errors='replace')
        assert not re.search('out of sync|consistency failure|VM execution aborted|Script error',log,re.I)
        rows=[s for s in log.splitlines() if s.startswith('LIMIT1143 ')]
        results.append(rows)
    assert results[0]==results[1] and len(results[0])>0,(codes,results)
    assert all(any(s.startswith('LIMIT1143 '+start) for s in results[0])
               for start in ('upper 169 200 1','restored 850 500 1 311 187 2',
                             'vacancies 851 498 1 310 186 2','step 1000 500 1 311 187 2')),results
    print('Matched peer checkpoints',len(results[0]),'exit codes',codes)
    (HERE/'peers.json').write_bytes((json.dumps(dict(exits=codes,matching_peers=2,markers=results[0]),
                                                   indent=2)+'\n').encode())


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('engine','game','start','out'):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    check(args.engine.resolve(),args.game.resolve(),args.start.resolve(),args.out.resolve())
