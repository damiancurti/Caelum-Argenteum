"""Run the social-life integration scene using the project's local engine."""
import argparse
import json
import re
from pathlib import Path
import subprocess
import sys
import time
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'assets/validation_1147'))
from terminal import DEFAULT_ENGINE, DEFAULT_GAME, SETTINGS, room


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    parser.add_argument('--cards',action='store_true',help='Run complete private games and live topic checks')
    parser.add_argument('--map',default='MAROOM')
    parser.add_argument('--tone',action='store_true',help='Test a private direction on the first Ronnie page')
    parser.add_argument('--engine',type=Path,default=DEFAULT_ENGINE)
    parser.add_argument('--game',type=Path,default=DEFAULT_GAME)
    args = parser.parse_args()
    out = ROOT/'build/1149'/str(time.time_ns())
    out.mkdir(parents=True)
    print(out,flush=True)
    source = ROOT/'src'
    script = Path(__file__).with_name('preview.zs').read_bytes()
    override = None
    if args.tone:
        import build_dialogue_index as index
        _,catalogue = index.load_catalogue(source)
        doc = json.loads((source/index.branches.SOURCE).read_bytes())
        key = '43312:ronnie_gate'
        _,_,page = next(row for row in index.branches.anchors(catalogue,index.field) if row[0]==key)
        sample = dict(anchor=key,source=index.field(page,'dialog'),nodes=[dict(id='root',options=[],mood='happy')])
        doc['branches'] = [b for b in doc['branches'] if b['anchor']!=key]+[sample]
        _,rule = index.branches.compile_graph(doc,catalogue,index.field,index.blocks)
        override = rule.encode()
    with zipfile.ZipFile(out/'preview.pk3','w') as package:
        for path in sorted((source/'caelum').rglob('*.zs')):
            data = override if override and path==source/index.branches.RUNTIME else path.read_bytes()
            package.writestr(zipfile.ZipInfo(path.relative_to(source).as_posix()),data)
        for path in sorted((source/'models/caelum/social').rglob('*.iqm')):
            package.writestr(zipfile.ZipInfo(path.relative_to(source).as_posix()),path.read_bytes())
        package.writestr('ZSCRIPT','version "4.14.2"\n#include "preview.zs"\n')
        package.writestr('preview.zs',script)
        package.writestr('MAPINFO','gameinfo { AddEventHandlers="CaelumDailyTest" }\nmap MAROOM "Vida cotidiana" { nointermission UnFreezeSinglePlayerConversations }\n')
        package.writestr('MODELDEF',(source/'caelum/data/social.modeldef').read_bytes())
        package.writestr('LANGUAGE',(source/'LANGUAGE').read_bytes())
        package.writestr('maps/MAROOM.wad',room())
    commands=['wait 75','event life_close','netevent life_setup','wait 12','event life_close',
              'r_drawplayersprites 0','crosshair 0','fov 90','show_messages 0',
              'bind g "netevent life_slam"', 'bind o "netevent life_kiss"',
              'bind h "netevent life_hello"', 'bind p "netevent life_pair"',
              'bind f "netevent life_celebrate"', 'bind y "netevent life_joy"','bind x "netevent life_clap"',
              'bind k "netevent life_walk"', 'bind j "netevent life_single"',
              'bind r "netevent life_native; wait 10; netevent life_direct"',
              'bind v "netevent life_guard; wait 8; netevent life_direct"',
              'bind m "netevent life_vendor; wait 8; netevent life_direct"',
              'bind 1 "netevent life_game 0"', 'bind 2 "netevent life_game 3"',
              'bind 3 "netevent life_game 2"', 'bind 4 "netevent life_game 4"',
              'bind b "netevent life_finish"', 'bind n "netevent life_sample"',
              'bind t "netevent life_reset"']
    if args.check:
        commands+=['wait 60','netevent life_log','screenshot start.png']
        if args.cards:
            assert args.map=='MAROOM'
            commands+=['netevent life_facts','wait 5','netevent life_natural','wait 5']
            for _ in range(8):
                for kind in (0,3,2,4):
                    commands+=[f'netevent life_audit {kind}','wait 1']
            commands+=['netevent life_tie','wait 1']
            for game in [0,3,2,4]:
                commands+=[f'netevent life_game {game}', 'wait 20', f'screenshot game{game}.png',
                           'netevent life_finish','wait 12',f'screenshot end{game}.png']
            commands+=['netevent life_sample','wait 25','screenshot rain.png','wait 103','screenshot second.png']
        elif args.map=='MAROOM':
            commands+=['netevent life_slam','wait 32','screenshot slam.png','netevent life_log','wait 115',
                       'screenshot reply.png','netevent life_log','netevent life_kiss','wait 34','screenshot kiss.png',
                       'netevent life_joy','wait 34','screenshot joy.png','netevent life_clap','wait 34','screenshot clap.png',
                       'netevent life_hello','wait 27','screenshot hello.png','netevent life_log',
                       'netevent life_walk','wait 45','screenshot walk.png','netevent life_log',
                       'netevent life_celebrate','wait 35','screenshot cheer_walk.png','netevent life_log',
                       'wait 116','screenshot clap_walk.png','netevent life_log',
                       'netevent life_single','wait 59','screenshot single.png','netevent life_log',
                       'netevent life_guard','wait 6','netevent life_direct','wait 30','screenshot guard.png','netevent life_log',
                       'wait 47','netevent life_log','netevent life_vendor','wait 7','netevent life_direct','wait 32',
                       'screenshot vendor.png','netevent life_log','wait 50','netevent life_log',
                       'netevent life_native','wait 10','netevent life_direct','wait 32','netevent life_log',
                       'screenshot native.png','event life_back','wait 20','netevent life_log']
        else:
            commands+=['wait 120','netevent life_log','netevent life_pair','wait 40','netevent life_log','screenshot street.png']
            if args.map=='CABAIRES':
                commands+=['netevent life_square','wait 14','screenshot plaza.png']
            if args.map=='MAP03':
                commands+=['netevent life_siege','wait 180','netevent life_log']
        commands+=['wait 5','quit']
    # Keep each GZDoom command buffer short enough for wait chains.
    name='test.cfg'
    for offset in range(0,len(commands),28):
        batch=commands[offset:offset+28]
        more=f'next{offset}.cfg'
        if offset+28<len(commands):
            batch.append('exec '+more)
        (out/name).write_text('; '.join(batch)+'\n')
        name=more
    (out/'session.ini').write_text(SETTINGS)
    cmd=[str(args.engine.resolve(strict=True)),'-noautoload','-nosound','-iwad',str(args.game.resolve(strict=True)),
         '-file',str(out/'preview.pk3'),'-config',str(out/'session.ini'),'-savedir',str(out),
         '-window','-width','1280','-height','720','+logfile',str(out/'engine.log'),
         '+map',args.map,'+exec',str(out/'test.cfg')]
    startup=subprocess.STARTUPINFO()
    if args.check:
        startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow=0
    with (out/'stdout.log').open('wb') as log:
        process=subprocess.Popen(cmd,cwd=out,stdout=log,stderr=subprocess.STDOUT,startupinfo=startup)
        print('Engine',process.pid,flush=True)
        try:
            process.wait(timeout=80 if args.check else None)
        except subprocess.TimeoutExpired:
            process.terminate()
            raise
    if args.check:
        text=(out/'engine.log').read_text(encoding='utf8',errors='replace')
        print('\n'.join(x for x in text.splitlines() if 'DAILY ' in x))
        assert process.returncode==0 and 'DAILY READY' in text and 'VM execution aborted' not in text
        assert all((out/x.split()[1]).is_file() for x in commands if x.startswith('screenshot '))
        counts = [int(v) for v in re.findall(r'DAILY STATE \d+ people (\d+)',text)]
        if args.cards:
            assert 'DAILY FACTS 1' in text and 'DAILY AUTO 1 greeting 1' in text
            for kind in (0,3,2,4):
                assert text.count(f'AUDIT PASS {kind} moves')==8
            for game in [0,3,2,4]:
                assert f'DAILY CARDS {game} complete 1 valid 1' in text
            assert 'SAMPLE 1 price' in text
            assert 'DAILY TIE 0' not in text
        elif args.map=='MAROOM':
            if args.tone:
                assert 'DAILY CUE 23 page 56' in text
            assert counts[0]==2 and 'turn 2' in text and 'DAILY NATIVE 1' in text
            assert 'PRESENTER CaelumRonnie active 1 view 1 model 2' in text
            assert 'PRESENTER CaelumRonnie active 0 view 0 model 0' in text
            for who in ['CaelumPortDefender','CaelumCityMerchant']:
                assert f'PRESENTER {who} active 0 view 1' in text
                assert f'PRESENTER {who} active 0 view 0' in text
            assert 'people 4 speaking 1' in text and 'people 3 speaking 1' in text
        elif args.map in ('MAP03','CABAIRES'):
            assert 0<max(counts)<=24 and 'solo 1' in text
            assert max(map(int,re.findall(r'steps (\d+)',text)))>0
            if args.map=='CABAIRES':
                assert 'DAILY SQUARE 1' in text and 'label Civil' in text
            if args.map=='MAP03':
                assert counts[-1]==0 and 'siege 1' in text
        print('PASS', args.map)


if __name__=='__main__':
    main()
