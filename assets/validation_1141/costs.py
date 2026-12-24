"""Match the two instrumented runs. Inclusive clock samples overlap."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'validation_1139'))
from report import HASHES, VIEWS, methods, write
from check_outcomes import snapshot


def collect(root, target, control):
    samples = {}
    reference = (control or root)/'base-500-r1'
    base = json.loads((reference/'summary.json').read_bytes())
    data = snapshot(reference)
    for mode in ('base','logic'):
        folder = reference if mode == 'base' else root/(mode+'-500-r1')
        raw = json.loads((folder/'summary.json').read_bytes())
        assert all(base[k] == raw[k] for k in HASHES)
        assert snapshot(folder) == data
        for view in VIEWS:
            for edge in ('begin','end'):
                current = raw['views'][view][edge]
                assert current['census'] == 500
                for key,value in base['views'][view][edge].items():
                    if key != 'ms':
                        assert current[key] == value, (view,edge,key)
        log = (folder/'process.log').read_text(encoding='utf8',errors='replace')
        for row in methods(folder,raw,log):
            assert row['tics']==299
            pair = samples.setdefault((row['view'],row['method']), {})
            pair[mode] = row
    output = []
    for (view,name), pair in samples.items():
        if name == 'CaelumThermalShelter.TraceWind':
            # Before exact reuse every call to WindBlocked ran the ray loop in
            # this ranch-free checkpoint. Its inclusive time is reported above.
            pair['base'] = dict(calls_per_tic=samples[view,'CaelumThermalShelter.WindBlocked']['base']['calls_per_tic'],
                                inclusive_ms_per_tic='')
        a,b = pair['base'],pair['logic']
        output.append(dict(view=view,method=name,elapsed_tics=b['tics'],
                           base_calls=a['calls_per_tic'],logic_calls=b['calls_per_tic'],
                           base_ms=a['inclusive_ms_per_tic'],logic_ms=b['inclusive_ms_per_tic']))
    write(target,output)
    print(len(output),'paired script samples, matched final bodies')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    parser.add_argument('target',type=Path)
    parser.add_argument('--control',type=Path,help='Reuse an earlier instrumented control for the same checkpoint')
    args = parser.parse_args()
    collect(args.root,args.target,args.control)
