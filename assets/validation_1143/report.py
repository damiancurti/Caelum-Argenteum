"""Verify #1143 census transitions and reservation balances from private engine runs."""
import argparse
import csv
from pathlib import Path
import re
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FIELDS = ('age census dense attackers defenders outside admitted remaining pending '
          'unresolved peak seen199 seen200 renderer').split()


def read(folder):
    log = (folder/'engine.log').read_text(encoding='utf8',errors='replace')
    assert not re.search(r'VM execution aborted|Script error|Execution could not continue',log)
    with ZipFile(folder/'probe.pk3') as z:
        scripts = [name for name in z.namelist() if name.startswith('caelum/') and name.endswith('.zs')]
        for name in scripts:
            if name.endswith(('CaelumPhysicalHazards.zs','CaelumSewerMaze.zs')):
                continue
            assert z.read(name).replace(b'\r\n',b'\n') == (ROOT/'src'/name).read_bytes().replace(b'\r\n',b'\n'),name
        assert any(n.endswith('CaelumSiegeReinforcements.zs') for n in scripts)
        assert any(n.endswith('CaelumHouseResidents.zs') for n in scripts)
    rows = []
    for line in log.splitlines():
        if line.startswith('LIMIT1143 '):
            _,phase,*values = line.split()
            assert len(values) == len(FIELDS)
            row = dict(phase=phase,**dict(zip(FIELDS,map(int,values))))
            assert row['peak']<=500 and row['census']<=500
            assert row['dense']==row['renderer']==int(row['census']>=200)
            assert row['attackers']+row['defenders']+row['outside']<=500
            assert row['admitted']+row['remaining']==6600
            rows.append(row)
    assert rows
    return rows,log


def check(root, target, travel):
    table = []
    for mode in ('natural','start','reload','travel'):
        rows,log = read(root/(travel if mode=='travel' else mode))
        keyed = {r['phase']:r for r in rows}
        if mode in ('start','natural'):
            assert keyed['lower']['census']==199 and keyed['upper']['census']==200
            assert 'OLD1143 0 0' in log
            groups = re.findall(r'^GROUP1143 (\d+) (\d+) (\d+)',log,re.M)
            assert len(groups)==8
            for i,group in enumerate(groups,1):
                n,a,d = map(int,group)
                assert n==i and a+d+n==500 and a==round((500-n)*0.625)
            if mode=='natural':
                assert [r['census'] for r in rows if r['age'] in (300,500,800,1200)]==[289,389,489,500]
                assert 'burst' not in keyed
            else:
                assert keyed['burst']['attackers']==312
        if mode=='reload':
            for name in ('restored','blocked'):
                r=keyed[name]
                assert (r['census'],r['admitted'],r['remaining'],r['pending'])==(500,311,6289,89)
            assert keyed['vacancies']['census']==498
            r=keyed['end']
            assert (r['admitted'],r['remaining'],r['pending'],r['unresolved'])==(312,6288,88,413)
            assert 'AWAY1143 open 312 187 1' in log and 'AWAY1143 closed' in log
        if mode=='travel':
            assert 'HUB1143 MAP03 1 0' in log.split('HUB1143 CAH000 0 0')[-1] and 'HUB1143 CAH000' in log
        r=keyed['save' if mode=='start' else 'end']
        assert (r['census'],r['attackers'],r['defenders'],r['outside'])==(500,312,187,1)
        table.extend(dict(run=mode,**r) for r in rows)
    with target.open('w',encoding='utf8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(table[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(table)
    print(len(table),'observations verified across all four sessions')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    parser.add_argument('target',type=Path)
    parser.add_argument('--travel',default='travel')
    args=parser.parse_args()
    check(args.root,args.target,args.travel)
