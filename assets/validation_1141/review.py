"""Re-read Vulkan intervals and check engine, script, rendering and replay identity."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
from statistics import median
import sys
import subprocess
from zipfile import ZipFile
from PIL import Image, ImageChops, ImageStat

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'assets/validation_1139'))
from report import intervals, HASHES, VIEWS, COUNTERS, PATTERN, write

CONFIGS = {'base':0, 'view':1, 'lod':2, 'render':3, 'full':3, 'logic':0,
           'routes':0, 'state':0, 'ambient':0, 'combined':1}


def changes(old, current):
    # Compare original screenshots, excluding the top 18 rows with the live FPS clock.
    with Image.open(old) as src, Image.open(current) as dst:
        assert src.size == dst.size == (1280,720)
        diff = ImageChops.difference(src.convert('RGB'), dst.convert('RGB')).crop((0,18,1280,720))
        return round(sum(ImageStat.Stat(diff).mean)/3,5)


def check(root, out, name, official, pilot):
    # The pilot used a conservative line-count rejection before the exact ray cache.
    pilot_wind = None
    if pilot:
        pilot_wind = subprocess.check_output(['git','show',
            'ebcc9656f3f30387b90d77454be821339f7c6d4b:src/caelum/survival/CaelumThermalEnvironment.zs'],cwd=ROOT)
    raw = json.loads((root/'base-500-r1/summary.json').read_bytes())
    assert raw['case']=='500' and raw['window_tics']==300
    hashes = {k: raw[k] for k in HASHES}
    rows = []
    detail = None
    for path in sorted(root.glob('*-500-r*/summary.json')):
        folder = path.parent
        record = json.loads(path.read_bytes())
        mode = record['release']
        assert folder.name == f"{mode}-500-r{record['repeat']}"
        assert all(record[k]==raw[k] for k in HASHES)
        assert list(record['views'])==list(VIEWS) and record['window_tics']==300
        config = (folder/'native.ini').read_text(errors='replace').lower().splitlines()
        assert {'r_models=true','snd_mastervolume=0.05','i_pauseinbackground=false'} <= set(config)
        log = (folder/'process.log').read_text(errors='replace')
        assert not re.search(r'VM execution aborted|Unknown command|Script error|Execution could not continue',log)
        counters = [tuple(map(int,r)) for r in re.findall(r'^CITY1141 (\d+) (\d+) (\d+) (\d+) (\d+)',log,re.M)]
        if not official:
            assert '60 bindings, 6 variants' in log and counters
        snapshots = re.findall(PATTERN,(folder/'benchmarks.txt').read_text(errors='replace'),re.S)
        assert len(snapshots)==3
        with ZipFile(folder/'diagnostic.pk3') as z:
            params = 'caelum/data/citydetail.txt'
            if not official:
                content = sha256(z.read(params)).hexdigest()
                if detail is None:
                    detail = content
                assert content == detail
            activation = {'CaelumPlayer.zs','CaelumPopulationState.zs'}
            parts = {'routes': {'CaelumBarracasMarch.zs','CaelumPortDefender.zs'},
                     'state': {'CaelumAltitudeService.zs','CaelumBreathing.zs'},
                     'ambient': {'CaelumThermalEnvironment.zs'}}
            expected = set() if official and mode == 'base' else activation.copy()
            if mode in ('full','logic','combined'):
                expected.update(*parts.values())
            elif mode in parts:
                expected.update(parts[mode])
            selected = set()
            for entry in z.namelist():
                if not entry.startswith('caelum/') or not entry.endswith('.zs'):
                    continue
                if entry in ('caelum/world/CaelumSiegeReinforcements.zs','caelum/world/CaelumHouseResidents.zs'):
                    continue
                src = ROOT/'src'/entry
                selected.add(src.name)
                script = pilot_wind if pilot and src.name=='CaelumThermalEnvironment.zs' else src.read_bytes()
                assert z.read(entry).replace(b'\r\n',b'\n') == script.replace(b'\r\n',b'\n'),entry
            assert selected == expected,(folder,selected,expected)
            if official:
                assert params not in z.namelist()
            if name in ('stock','clean','exact_stock','exact_clean'):
                assert b'BODY1141' in z.read('ZSCRIPT')
        for i,(view,data,dt) in enumerate(intervals(folder,record)):
            for edge in ('begin','end'):
                obs = data[edge]
                assert obs['camera_active']==1 and obs['census']==500
                for key, expected in raw['views'][view][edge].items():
                    if key!='ms':
                        assert obs[key]==expected,(mode,view,key,obs[key],expected)
            assert float(snapshots[i][0]) == data['begin']['pitch']
            samples = [vals for vals in counters if data['begin']['tic']<vals[0]<data['end']['tic']]
            if not official:
                assert samples and all(v[1]==CONFIGS[mode] for v in samples)
            stats = [median(s[k] for s in samples) if samples else 0 for k in (2,3,4)]
            if not (CONFIGS[mode]&1):
                assert stats[2]==0
            if not (CONFIGS[mode]&2):
                assert stats[1]==0
            if not official and view=='gate_ground' and CONFIGS[mode]&1:
                assert stats[2]>=480
            if not official and view=='defender_street' and CONFIGS[mode]&2:
                assert stats[1]>0
            pic = f'view{i}.png'
            delta = changes(root/'base-500-r1'/pic, folder/pic)
            rows.append(dict(mode=mode, repeat=record['repeat'], view=view, intervals=len(dt),
                             over_60hz=sum(ms>1000/60 for ms in dt), fps=data['fps'],
                             p95_ms=data['p95_ms'], p99_ms=data['p99_ms'], max_ms=data['max_ms'],
                             tics_s=data['tics_s'], cpu_pct=round(data['system_cpu_percent_median'],3),
                             kept=stats[0], reduced=stats[1], rejected=stats[2], rgb_mae=delta,
                             **dict(zip(COUNTERS,map(int,snapshots[i][1:])))))
    write(out/(name+'.csv'),rows)
    (out/(name+'_inputs.json')).write_bytes((json.dumps(dict(hashes,detail_manifest=detail),
                                           indent=2,sort_keys=True)+'\n').encode())
    for mode in sorted({r['mode'] for r in rows}):
        print(mode,*[[round(median(r[k] for r in rows if r['mode']==mode and r['view']==view),2)
                      for view in VIEWS] for k in ('fps','p99_ms')])
    print(len(rows),'matched windows,',sum(r['intervals'] for r in rows),'verified frame intervals')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('--name',default='urban')
    parser.add_argument('--official',action='store_true')
    parser.add_argument('--pilot',action='store_true',help='Check initial comparison against the first script commit')
    args=parser.parse_args()
    check(args.root,args.out,args.name,args.official,args.pilot)
