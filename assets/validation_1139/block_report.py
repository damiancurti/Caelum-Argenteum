"""Check per-layout saves, actual overlay content, population and all camera markers."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import zipfile

from report import HASHES, PATTERN, COUNTERS, VIEWS, intervals, write


def verify(root, target):
    partition = json.loads((root/'partition.json').read_bytes())
    for group in partition['groups'].values():
        assert len(group.pop('sectors')) == group['components']
    rows = []
    for case, views in [('peace', VIEWS[:2]), ('500', VIEWS)]:
        samples = sorted(root.glob(f'*-{case}-r*/summary.json'))
        if not samples:
            continue
        control = json.loads((root/f'original-{case}-r1/summary.json').read_bytes())
        saves = {}
        for path in samples:
            raw = json.loads(path.read_bytes())
            mode = raw['release']
            assert raw['case'] == case and list(raw['views']) == list(views)
            assert all(raw[k] == control[k] for k in HASHES if k != 'checkpoint_sha256')
            assert raw['window_tics'] == 300 and raw['map03_sha256'] == partition['original_sha256']
            with zipfile.ZipFile(path.with_name('diagnostic.pk3')) as overlay:
                if mode == 'split':
                    assert sha256(overlay.read('maps/MAP03.wad')).hexdigest() == partition['variant_sha256']
                else:
                    assert mode == 'original' and 'maps/MAP03.wad' not in overlay.namelist()
            assert saves.setdefault(mode, raw['checkpoint_sha256']) == raw['checkpoint_sha256']
            snapshots = re.findall(PATTERN, path.with_name('benchmarks.txt').read_text(errors='replace'), re.S)
            assert len(snapshots) == len(views)
            for i, (view, data, dt) in enumerate(intervals(path.parent, raw)):
                match = True
                for edge in ('begin', 'end'):
                    obs, ref = data[edge], control['views'][view][edge]
                    for key in ('tic', 'camera_active', 'census', 'attackers', 'defenders', 'machines',
                                'x', 'y', 'z', 'yaw', 'pitch'):
                        assert obs[key] == ref[key], (mode, case, view, key, obs[key], ref[key])
                    match &= all(obs[k] == ref[k] for k in obs if k != 'ms')
                assert float(snapshots[i][0]) == data['begin']['pitch']
                rows.append(dict(case=case, mode=mode, repeat=raw['repeat'], view=view,
                                 matched=int(match), intervals=len(dt), over_60hz=sum(ms > 1000/60 for ms in dt),
                                 fps=data['fps'], p95_ms=data['p95_ms'], p99_ms=data['p99_ms'],
                                 max_ms=data['max_ms'], tics_s=data['tics_s'],
                                 cpu_pct=round(data['system_cpu_percent_median'], 3),
                                 **dict(zip(COUNTERS, map(int, snapshots[i][1:])))))
        assert set(saves) == {'original', 'split'}
        if case == '500':
            assert saves['original'] != saves['split']
            partition['saves'] = saves
    assert rows
    write(target/'blocks.csv', rows)
    (target/'partition.json').write_bytes((json.dumps(partition, indent=2, sort_keys=True)+'\n').encode())
    print(len(rows), 'layout windows,', sum(row['matched'] for row in rows), 'exact marker matches')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('target', type=Path)
    args = parser.parse_args()
    verify(args.root, args.target)
