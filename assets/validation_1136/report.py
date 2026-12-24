"""Audit Barracas frame intervals against native checkpoints and write compact evidence."""
import argparse
import csv
import json
import re
from pathlib import Path
from statistics import median

VIEWS = ('gate_front', 'gate_ground', 'defender_street')
HASHES = ('game_sha256', 'checkpoint_sha256', 'map03_sha256', 'engine_sha256', 'layer_sha256')


def observations(folder, control):
    raw = json.loads((folder/'summary.json').read_bytes())
    assert raw['window_tics'] == 300 and raw['case'] == '500'
    assert all(raw[k] == control[k] for k in HASHES)
    with (folder/'presentation.csv').open() as stream:
        lines = stream.readlines()
    assert lines[-1].startswith('# complete rows=')
    frames = list(csv.DictReader(row for row in lines if not row.startswith('#')))
    assert len(frames) == int(lines[-1].split('=')[1])
    assert len({f['PID'] for f in frames}) == 1
    for view in VIEWS:
        data, reference = raw['views'][view], control['views'][view]
        match = True
        for edge in ['begin', 'end']:
            values = data[edge]
            assert values['census'] == 500 and values['camera_active'] == 1
            match &= all(values[k] == v for k, v in reference[edge].items() if k != 'ms')
        left, right = data['marker_qpc_ms']
        window = [f for f in frames if left+150 < float(f['EntryQPCms']) < right-150]
        assert len({f['Swapchain'] for f in window}) == 1
        assert all(f['Result'] == '0' for f in window)
        times = [float(f['EntryQPCms']) for f in window]
        dt = [b-a for a, b in zip(times, times[1:])]
        assert min(dt) > 0 and len(dt) == data['frames']
        assert abs(1000*len(dt)/sum(dt)-data['fps']) < .001
        yield dict(mode=raw['release'], repeat=raw['repeat'], view=view, matched=int(match),
                   intervals=len(dt), over_60hz=sum(ms > 1000/60 for ms in dt),
                   fps=data['fps'], p95_ms=data['p95_ms'], p99_ms=data['p99_ms'],
                   max_ms=data['max_ms'], tics_s=data['tics_s'],
                   cpu_pct=data['system_cpu_percent_median'])


def costs(root, target):
    # Cumulative per-actor counters are summed by the existing boundary markers.
    labels = ('clock', 'vision', 'presence', 'setup', 'breath', 'services', 'motion_setup',
              'native_states', 'post_native', 'thermal', 'contacts', 'health', 'offense',
              'resources', 'sample_ms', 'sample_calls')
    rows = []
    for path in sorted(root.glob('profile-500-r*/summary.json')):
        raw = json.loads(path.read_bytes())
        log = (path.parent/'engine.log').read_text(errors='replace')
        samples = {(int(i), int(edge), int(k)): float(value)
                   for i, edge, k, value in re.findall(r'^COST1136 (\d) (\d) (\d+) ([\d.]+)', log, re.M)}
        for index, view in enumerate(VIEWS):
            edges = raw['views'][view]
            elapsed = edges['end']['tic']-edges['begin']['tic']
            row = dict(repeat=raw['repeat'], view=view, tics=int(elapsed))
            for j, key in enumerate(labels):
                amount = samples[index, 0, j] - samples[index, 1, j]
                row[key] = round(amount/elapsed, 5)
            rows.append(row)
    if rows:
        with target.open('w', newline='', encoding='utf8') as f:
            writer = csv.DictWriter(f, list(rows[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)


def report(root, target):
    control = json.loads((root/'base-500-r1/summary.json').read_bytes())
    rows = [r for path in sorted(root.glob('*-500-r*/summary.json'))
            for r in observations(path.parent, control)]
    with target.open('w', newline='', encoding='utf8') as f:
        writer = csv.DictWriter(f, list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print({k: control[k] for k in HASHES})
    for mode in sorted({r['mode'] for r in rows}):
        selected = [r for r in rows if r['mode'] == mode]
        def med(key):
            return [round(median(r[key] for r in selected if r['view'] == v), 2) for v in VIEWS]
        print(mode, len(selected)//3, med('fps'), med('p95_ms'), med('p99_ms'),
              'matched', sum(r['matched'] for r in selected), '/', len(selected))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('runs', type=Path)
    cli.add_argument('csv', type=Path)
    args = cli.parse_args()
    report(args.runs, args.csv)
    costs(args.runs, args.csv.with_name("costs.csv"))
