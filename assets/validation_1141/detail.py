"""Derive two static OBJ tiers from the existing city art. Retain original texture coordinates."""
import argparse
from collections import defaultdict
import csv
import math
from pathlib import Path
import zipfile

PREFIX = 'models/caelum/'
TARGETS = ('props/', 'architecture/period/town', 'architecture/barracas/', 'architecture/shops/',
           'siege/ca_mansion_door', 'siege/ca_framed_house_door', 'siege/ca_barricade', 'siege/ca_siege_gate')


def generate(data):
    vertices, source, faces, owner = [], [], [], {}
    material = None
    smoothing = 's off'
    parent = []

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for line in data.decode('utf8').splitlines():
        fields = line.split()
        if not fields:
            continue
        if fields[0] == 'usemtl':
            material = line
        elif fields[0] in ('v', 'vt', 'vn'):
            source.append(line)
            if fields[0] == 'v':
                vertices.append(tuple(float(v) for v in fields[1:4]))
        elif fields[0] == 'f':
            assert material and len(fields) in (4, 5)
            ids = [int(v.split('/')[0])-1 for v in fields[1:]]
            assert all(0 <= v < len(vertices) for v in ids)
            index = len(faces)
            faces.append((material, line, ids))
            parent.append(index)
            for v in ids:
                # Coordinates join split UV vertices without averaging across seams.
                a = owner.setdefault(vertices[v], index)
                parent[root(index)] = root(a)
        elif fields[0] == 's':
            assert not faces
            smoothing = line
        elif fields[0] not in ('g','o','mtllib') and not fields[0].startswith('#'):
            raise ValueError(line)
    groups = defaultdict(list)
    for i in range(len(faces)):
        groups[root(i)].append(i)
    sizes = {}
    for key, group in groups.items():
        axes = list(zip(*(vertices[v] for i in group for v in faces[i][2])))
        sizes[key] = max(max(x)-min(x) for x in axes)
    longest = max(sizes.values())
    radius = math.ceil(max(math.dist((0,0,0),v) for v in vertices))
    count = sum(len(face[2])-2 for face in faces)

    def tier(divisions):
        # Only detach small, independent details. Never decimate a wall, split a
        # connected surface or move a surviving vertex. Batch by original material.
        batches = defaultdict(list)
        triangles = 0
        for i,(mat,line,ids) in enumerate(faces):
            if sizes[root(i)]*divisions >= longest:
                batches[mat].append(line)
                triangles += len(ids)-2
        assert 0 < triangles <= count
        result = source + [smoothing]
        for mat, lines in batches.items():
            result.append(mat)
            result.extend(lines)
        return ('\n'.join(result)+'\n').encode(), triangles

    return radius, count, tier(30), tier(15)


def build(game, output, report):
    manifest, records = [], []
    with zipfile.ZipFile(game) as z, zipfile.ZipFile(output, 'w') as archive:
        def add(name,data):
            archive.writestr(zipfile.ZipInfo(name),data,compress_type=zipfile.ZIP_DEFLATED)
        for name in sorted(z.namelist()):
            if not name.startswith(PREFIX) or not name.endswith('.obj'):
                continue
            relative = name[len(PREFIX):]
            if not relative.startswith(TARGETS):
                continue
            radius, count, mid, low = generate(z.read(name))
            near, far = (2048,4096) if relative.startswith('architecture/') else (1024,2048)
            one = PREFIX+'detail/middle/'+relative
            two = PREFIX+'detail/low/'+relative
            add(one,mid[0])
            add(two,low[0])
            town = relative.startswith('architecture/period/town')
            binding = PREFIX+'architecture/barracas/house-960-1216.obj' if town else name
            if town:
                radius = math.ceil(1.2*radius)
            manifest.append(f'"{name}" "{binding}" "{one}" "{two}" {radius} {near} {far}')
            records.append([name,radius,near,far,count,mid[1],low[1]])
        add('caelum/data/citydetail.txt','\n'.join(manifest)+'\n')
    with report.open('w',newline='',encoding='utf8') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow('model radius middle_at low_at original middle low'.split())
        writer.writerows(records)
    print(len(records), 'meshes, triangles by tier', [sum(r[i] for r in records) for i in (4,5,6)])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('game','output','report'):
        parser.add_argument(arg,type=Path)
    args = parser.parse_args()
    build(args.game,args.output,args.report)
