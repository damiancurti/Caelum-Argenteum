"""Confirm the fixed MAP03 geometry and every reused ray result in the extra audit replay."""
from collections import Counter
from hashlib import sha256
import argparse
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent/'validation_v5_18_29'),str(HERE.parent/'generators')]
from check_urban_houses import textmap, blocks
from check_outcomes import snapshot
from report import HASHES, VIEWS


def verify(game, root, out):
    with ZipFile(game) as z:
        wad = z.read('maps/MAP03.wad')
    geom = textmap(wad)
    layout = {}
    for name in ('sector','linedef','thing'):
        layout[name] = Counter(int(x.get('special',0)) for x in blocks(geom,name))
    assert layout == {'sector': {0:392},'linedef': {0:35973,9:2394,160:97},'thing': {0:651}}
    first = root/'stock/base-500-r1'
    audit = root/'audit/logic-500-r1'
    reference = json.loads((first/'summary.json').read_bytes())
    check = json.loads((audit/'summary.json').read_bytes())
    assert all(check[k]==reference[k] for k in HASHES)
    assert reference['map03_sha256'] == sha256(wad).hexdigest()
    for view in VIEWS:
        for edge in ('begin','end'):
            for k,v in reference['views'][view][edge].items():
                if k!='ms':
                    assert check['views'][view][edge][k] == v,(view,edge,k)
    log = (audit/'process.log').read_text(encoding='utf8',errors='replace')
    checked = re.findall(r'^WIND1141 CHECKED (\d+)',log,re.M)
    assert len(checked)==1 and int(checked[0])>0
    assert 'WIND1141 DIVERGED' not in log
    assert snapshot(first)==snapshot(audit)
    evidence = dict(map03_sha256=reference['map03_sha256'],specials=layout,
                    repeated_wind_checks=int(checked[0]),divergent_results=0,
                    matched_npcs=len(snapshot(first)))
    out.write_bytes((json.dumps(evidence,sort_keys=True,indent=2)+'\n').encode('utf8'))
    print('Rechecked',checked[0],'wind hits with fresh line traces')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('game','root','out'):
        parser.add_argument(name,type=Path)
    args = parser.parse_args()
    verify(args.game,args.root,args.out)
