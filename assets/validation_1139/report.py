"""Cross-check native Vulkan traces, camera sweeps, snapshots and nested script timers."""
import argparse
import csv
import json
import math
from pathlib import Path
import re

HASHES = ('game_sha256', 'checkpoint_sha256', 'map03_sha256', 'engine_sha256', 'layer_sha256')
VIEWS = ('gate_front', 'gate_ground', 'defender_street')

SETTINGS = dict(lines='r_line_distance_cull=1024', sprites='r_sprite_distance_cull=1024',
                shadow='r_actorspriteshadow=0', thread='gl_multithread=false', models='r_models=false')
GATE_TESTS = {'pitch': (0, 46, 47, 89), 'reverse': (89, 47, 46, 0),
              'threshold': (40, 41, 42), 'back': (42, 41, 40)}
GROUPS = dict(fronts='CA454Facade31800', doors='CaelumHouseDoorVisual',
              signs='CaelumShopSign', work='CaelumCraftingStation')
COUNTERS = ('walls', 'wall_vertices', 'flats', 'flat_primitives', 'flat_vertices',
            'sprites', 'decals', 'portals', 'command_buffers')
PATTERN = (r'pitch = ([-\d.]+).*?Walls: (\d+) \([^\n]*?(\d+) vertices\)\s*'
           r'Flats: (\d+) \((\d+) primitives, (\d+) vertices\)\s*'
           r'Sprites: (\d+), Decals=(\d+), Portals: (\d+), Command buffers: (\d+)')


def write(path, rows):
    with path.open('w', encoding='utf8', newline='') as f:
        writer = csv.DictWriter(f, list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def intervals(folder, raw):
    with (folder/'presentation.csv').open() as stream:
        lines = stream.readlines()
    assert lines[-1].startswith('# complete rows=')
    frames = list(csv.DictReader(row for row in lines if not row.startswith('#')))
    assert len(frames) == int(lines[-1].split('=')[1])
    assert len({f['PID'] for f in frames}) == 1
    for view, data in raw['views'].items():
        left, right = data['marker_qpc_ms']
        window = [f for f in frames if left+150 < float(f['EntryQPCms']) < right-150]
        assert len({f['Swapchain'] for f in window}) == 1
        assert all(f['Result'] == '0' for f in window)
        times = [float(f['EntryQPCms']) for f in window]
        dt = sorted(b-a for a, b in zip(times, times[1:]))
        assert min(dt) > 0 and len(dt) == data['frames']
        assert abs(1000*len(dt)/sum(dt)-data['fps']) < .001
        for key, q in [('p95_ms', .95), ('p99_ms', .99), ('max_ms', 1)]:
            assert abs(dt[math.ceil(q*len(dt))-1]-data[key]) < .001
        yield view, data, dt


def methods(folder, raw, log):
    labels = (folder/'labels.txt').read_text().splitlines()
    samples = {(int(i), int(edge), int(k)): (int(n), float(value))
               for i, edge, k, n, value in re.findall(r'^COST1139 (\d+) (\d) (\d+) (\d+) ([\d.]+)', log, re.M)}
    assert len(samples) == len(VIEWS)*len(labels)*2
    for index, view in enumerate(VIEWS):
        edges = raw['views'][view]
        elapsed = edges['end']['tic']-edges['begin']['tic']
        for j, key in enumerate(labels):
            a, b = samples[index, 1, j], samples[index, 0, j]
            assert a[0] <= b[0] and a[1] <= b[1]
            yield dict(repeat=raw['repeat'], view=view, tics=int(elapsed), method=key,
                       calls_per_tic=round((b[0]-a[0])/elapsed, 5),
                       inclusive_ms_per_tic=round((b[1]-a[1])/elapsed, 5))


def summarize(root, target):
    rows, times = [], []
    control = json.loads((root/'base-500-r1/summary.json').read_bytes())
    sweep = json.loads((root/'pitch-500-r1/summary.json').read_bytes())
    assert list(control['views']) == list(VIEWS)
    for path in sorted(root.glob('*-500-r*/summary.json')):
        raw = json.loads(path.read_bytes())
        folder = path.parent
        mode = raw['release']
        assert folder.name == f"{mode}-500-r{raw['repeat']}"
        assert raw['window_tics'] == 300 and raw['case'] == '500'
        assert all(raw[k] == control[k] for k in HASHES)
        config = (folder/'native.ini').read_text(errors='replace').lower().splitlines()
        assert SETTINGS.get(mode, 'r_models=true') in config
        assert 'snd_mastervolume=0.05' in config and 'i_pauseinbackground=false' in config
        log = (folder/'process.log').read_text(errors='replace')
        hidden = dict(re.findall(r'^MASK1139 (\w+) (\d+)', log, re.M))
        expected = set(GROUPS.values()) if mode == 'static' else {GROUPS[mode]} if mode in GROUPS else set()
        assert set(hidden) == expected and all(int(n) > 0 for n in hidden.values()), mode
        if mode == 'costs':
            times.extend(methods(folder, raw, log))
        angles = GATE_TESTS.get(mode)
        refs = list((sweep if angles else control)['views'].values())
        if angles:
            assert list(raw['views']) == [f'down_{a}' for a in angles]
        else:
            assert list(raw['views']) == list(VIEWS)
        stats = []
        if angles or hidden or mode in ('render', 'models'):
            stats = re.findall(PATTERN, (folder/'benchmarks.txt').read_text(errors='replace'), re.S)
            assert len(stats) == len(raw['views']), mode
        for i, (view, data, dt) in enumerate(intervals(folder, raw)):
            for edge in ('begin', 'end'):
                obs = data[edge]
                ref = refs[i][edge]
                assert obs['census'] == 500 and obs['camera_active'] == 1
                # Sweep order changes pitch only. Match the same simulation boundary.
                if angles:
                    assert obs['pitch'] == angles[i]
                for key in ref:
                    if key != 'ms' and not (angles and key == 'pitch'):
                        assert obs[key] == ref[key], (mode, view, key, obs[key], ref[key])
            assert data['end']['tic']-data['begin']['tic'] == raw['window_tics']-1
            counters = dict.fromkeys(COUNTERS, '')
            if stats:
                assert float(stats[i][0]) == data['begin']['pitch']
                counters.update(zip(COUNTERS, map(int, stats[i][1:])))
            rows.append(dict(mode=mode, repeat=raw['repeat'], view=view,
                             start_tic=int(data['begin']['tic']), pitch=int(data['begin']['pitch']),
                             intervals=len(dt), over_60hz=sum(ms > 1000/60 for ms in dt),
                             fps=data['fps'], p95_ms=data['p95_ms'], p99_ms=data['p99_ms'],
                             max_ms=data['max_ms'], tics_s=data['tics_s'],
                             cpu_pct=round(data['system_cpu_percent_median'], 3),
                             hidden=sum(map(int, hidden.values())), **counters))
    write(target/'views.csv', rows)
    write(target/'methods.csv', times)
    write(target/'inputs.csv', [dict(name=k, sha256=control[k]) for k in HASHES])
    print(len(rows), 'verified windows,', len(times), 'timings')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('target', type=Path)
    args = parser.parse_args()
    summarize(args.root, args.target)
