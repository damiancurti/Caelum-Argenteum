"""Compare the final registered body states without retaining private save data."""
import argparse
from hashlib import sha256
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'assets/validation_1139'))
from report import write


def snapshot(folder):
    path=folder/'process.log'
    entries={}
    for line in path.read_text(encoding='utf8',errors='replace').splitlines():
        if not line.startswith('BODY1141 '):
            continue
        values=line.split()[1:]
        assert len(values)==18,values
        key=tuple(map(int,values[:2]))
        assert key not in entries
        entries[key]=line
    assert sum(k[0]==0 for k in entries)==312 and sum(k[0]==1 for k in entries)==187,folder
    return entries


def compare(root, out):
    report=[]
    for name, treatment in [('stock','logic'),('clean','full')]:
        reference=snapshot(root/name/'base-500-r1')
        cases=sorted((root/name).glob('*-500-r*/summary.json'))
        assert any(p.parent.name.startswith(treatment+'-') for p in cases)
        for path in cases:
            case,repeat=path.parent.name.split('-500-r')
            data=snapshot(path.parent)
            changes=[k for k in reference if reference[k]!=data.get(k)]
            digest=sha256(('\n'.join(data[k] for k in sorted(data))+'\n').encode()).hexdigest()
            report.append(dict(series=name,mode=case,repeat=int(repeat),bodies=len(data),differences=len(changes),sha256=digest))
            if changes:
                print('First change',reference[changes[0]],data.get(changes[0]))
    write(out,report)
    if any(row['differences'] for row in report):
        raise SystemExit('Divergent actor state')
    print('All 499 individual actor records agree within each engine')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    parser.add_argument('out',type=Path)
    args=parser.parse_args()
    compare(args.root,args.out)
