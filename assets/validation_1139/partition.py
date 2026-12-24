"""Split disconnected Barracas sector components in a disposable overlay only."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import zipfile

from shapely import get_num_coordinates, Point, STRtree
from homes import blocks, collision, textmap, things


def pack(text):
    blob = text.encode()
    end = 12 + len(blob)
    return (struct.pack('<4sII', b'PWAD', 3, end) + blob
            + struct.pack('<II8s', 12, 0, b'MAP03')
            + struct.pack('<II8s', 12, len(blob), b'TEXTMAP')
            + struct.pack('<II8s', end, 0, b'ENDMAP'))


def partition(wad):
    source = textmap(wad)
    sectors, shapes, _ = collision(source)
    original = re.findall(r'\bsector\s*\{[^}]*\}', source)
    fields = list(blocks(source, 'sector'))
    assert len(fields) == len(original) == len(sectors)
    vertices = [(float(p['x']), float(p['y'])) for p in blocks(source, 'vertex')]
    sides = [int(p['sector']) for p in blocks(source, 'sidedef')]
    people = things(source)
    diagnostics = {}
    trees, identifiers, extra = {}, {}, []
    # These four large untagged sectors carry the roads, entrances and roof blocks.
    for sector in [0, 25, 26, 28]:
        assert fields[sector]['id'] == '0' and 'special' not in fields[sector]
        shape = shapes[sector]
        parts = sorted(shape.geoms, key=lambda p: (-p.area, p.bounds))
        trees[sector] = STRtree(parts)
        identifiers[sector] = [sector]
        for _ in parts[1:]:
            identifiers[sector].append(len(original)+len(extra))
            extra.append(original[sector])
        counts = Counter(p['type'] for p in people if shape.covers(Point(p['x'], p['y'])))
        diagnostics[sector] = dict(components=len(parts), coordinates=int(get_num_coordinates(shape)),
                                   area=shape.area, things=dict(counts), sectors=identifiers[sector])
    edits = {}
    for line in blocks(source, 'linedef'):
        x, y = vertices[int(line['v1'])]
        u, v = vertices[int(line['v2'])]
        for label in ('sidefront', 'sideback'):
            side = int(line.get(label, -1))
            if side < 0 or sides[side] not in trees:
                continue
            old = sides[side]
            indices = trees[old].query(Point((x+u)/2, (y+v)/2), predicate='intersects')
            assert len(indices) == 1, (side, old, indices)
            new = identifiers[old][indices[0]]
            assert edits.setdefault(side, new) == new

    indices = iter(range(len(sides)))

    def rewrite(match):
        side = next(indices)
        if side not in edits:
            return match[0]
        return re.sub(r'\bsector\s*=\s*\d+', 'sector='+str(edits[side]), match[0])

    result = re.sub(r'\bsidedef\s*\{[^}]*\}', rewrite, source) + '\n' + '\n'.join(extra) + '\n'
    assert next(indices, None) is None
    # Every side still refers to identical floor, ceiling, lighting, material and tag data.
    updated = list(blocks(result, 'sector'))
    assert all(fields[sides[i]] == updated[int(p['sector'])] for i, p in enumerate(blocks(result, 'sidedef')))
    rebuilt, regions, _ = collision(result)
    for sector, ids in identifiers.items():
        assert all(rebuilt[i] == sectors[sector] for i in ids)
        assert sum(regions[i].area for i in ids) == shapes[sector].area
    assert things(result) == people
    variant = pack(result)
    return variant, dict(original_sha256=sha256(wad).hexdigest(), variant_sha256=sha256(variant).hexdigest(),
                         before=len(sectors), after=len(rebuilt), groups=diagnostics)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('game', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    with zipfile.ZipFile(args.game) as package:
        content, evidence = partition(package.read('maps/MAP03.wad'))
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out/'split.wad').open('xb') as f:
        f.write(content)
    (args.out/'partition.json').write_bytes((json.dumps(evidence, indent=2, sort_keys=True)+'\n').encode())
    print(evidence['before'], 'to', evidence['after'], 'sectors', evidence['variant_sha256'])
