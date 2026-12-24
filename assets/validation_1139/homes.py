"""Audit exterior geometry and paired home destinations in an installed game package."""
from collections import Counter, defaultdict
import argparse
import json
from pathlib import Path
import re
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'assets/validation_v5_18_29'))
from check_urban_houses import HUB_NAME, blocks, positions, street_name, textmap, things
from check_urban_geometry import audit, collision
from shapely.geometry import box


def source(path):
    return json.loads((ROOT/'assets'/path).read_bytes())


def inspect_port(wad, names, failures):
    plan = source('barracas_redesign/LAYOUT.json')
    runtime = source('barracas_redesign/RUNTIME.json')
    portal = source('map06_port/HOUSE_HUBS.json')['portal_editor']
    roof = source('map06_port/INTERIORS.json')['height']
    street = wad('MAP03')
    people = things(street)
    hubs = {n for n in names if re.fullmatch('CAH[0-9]{3}', n)}
    homes = runtime['houses']
    assert hubs == {f"CAH{r['identity']:03}" for r in homes}
    entrances = Counter((p['arg0'], p['arg1'], p['x'], p['y']) for p in people if p['type'] == portal)
    returns = Counter((p['arg0'], p['x'], p['y']) for p in people if p['type'] == 1)
    sectors, shapes, index = collision(street)
    by_kind = Counter()
    open_floor = Counter()
    solid = set()
    for building in plan['buildings']:
        kind = building['kind']
        by_kind[kind] += 1
        plot = box(*building['bounds'])
        covered = 0.
        for idx in index.query(plot, predicate='intersects'):
            floor, ceiling = sectors[int(idx)]
            overlap = shapes[int(idx)].intersection(plot).area
            # #454 also lowers the residential sky to the roof itself.
            # Equal floor and ceiling heights close the entire volume.
            if floor == roof and ceiling >= floor:
                covered += overlap
            if floor <= 24 and ceiling-floor >= 76 and overlap > 0:
                open_floor[kind] += 1
                break
        if kind == 'house':
            if abs(covered-plot.area) > 0.01:
                failures.append(['MAP03', building['id'], 'raised footprint area', covered, plot.area])
            else:
                solid.add(building['id'])
    assert len(entrances) == sum(entrances.values()) == len(homes)
    for r in homes:
        n = r['identity']
        room = f'CAH{n:03}'
        inside = things(wad(room))
        if (r['building_id'] not in solid or entrances[(n, 0, *r['portal'][:2])] != 1
                or sum(p['type'] == 1 and p['arg0'] == 0 for p in inside) != 1
                or returns[(r['start_index'], *r['door_outside'][:2])] != 1
                or [(p['arg0'],p['arg1']) for p in inside if p['type'] == portal] != [(n, 1)]):
            failures.append(['MAP03', room, 'check pair and doorway'])
    return dict(buildings=dict(by_kind), solid_homes=len(solid), paired_maps=len(hubs),
                ground_space_by_kind=dict(open_floor), sectors=len(sectors),
                lines=sum(1 for _ in blocks(street,'linedef')), things=len(people))


def inspect(package):
    faults = []
    counts = {}
    with zipfile.ZipFile(package) as z:
        maps = {Path(n).stem.upper():n for n in z.namelist() if n.lower().startswith('maps/') and n.lower().endswith('.wad')}

        def wad(name):
            return textmap(z.read(maps[name]))

        cfg = source('campaign/URBAN_HOUSES.json')
        editor = cfg['portal_editor']
        by_sheet = defaultdict(list)
        for name in maps:
            match = HUB_NAME.fullmatch(name)
            if match:
                by_sheet[int(match[1])].append(int(match[2]))
        definitions = z.read('caelum/data/urban_houses.mapinfo').decode()
        declared = set(re.findall(r'\bmap\s+(UH\d{5})\b[^{}]*\{[^}]*cluster\s*=\s*434\b', definitions, re.I))
        assert declared == {n for n in maps if HUB_NAME.fullmatch(n)}
        declared = set(re.findall(r'\bmap\s+(CAH\d{3})\b[^{}]*\{[^}]*cluster\s*=\s*434\b',
                                   z.read('caelum/data/house_hubs.mapinfo').decode(), re.I))
        assert declared == {n for n in maps if re.fullmatch('CAH[0-9]{3}', n)}
        port = inspect_port(wad, maps, faults)
        print('Barracas', port, flush=True)
        for sheet, units in sorted(by_sheet.items()):
            outer = street_name(sheet)
            exterior = wad(outer)
            entries = things(exterior)
            counts[outer] = len(units)
            actual = Counter((p['arg0'], p['arg1'], p['arg2']) for p in entries if p['type'] == editor)
            assert actual == Counter((i, 0, sheet) for i in units), outer
            faults.extend(audit(exterior, outer, editor))
            for n in sorted(units):
                name = f'UH{sheet:02}{n:03}'
                interior = wad(name)
                rows = things(interior)
                assert [(p['arg0'],p['arg1'],p['arg2']) for p in rows if p['type'] == editor] == [(n,1,sheet)], name
                positions(entries, cfg['return_start']+n)
                positions(rows, 0)
                faults.extend(audit(interior, name, editor))
    return dict(port=port, streets=counts, urban_homes=sum(counts.values()), faults=faults)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('game',type=Path)
    cli.add_argument('output',type=Path)
    args = cli.parse_args()
    details = inspect(args.game)
    args.output.write_bytes((json.dumps(details, indent=2, sort_keys=True)+'\n').encode())
    print(len(details['streets']), 'streets,', details['urban_homes'], 'urban homes,',
          len(details['faults']), 'exceptions')
    if details['faults']:
        raise SystemExit(1)
