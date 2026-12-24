"""Recover an upright displacement curve from the shipped merchant hull."""
import argparse
from collections import defaultdict
from pathlib import Path
import math
import re

ROOT = Path(__file__).resolve().parents[2]
MESH = ROOT / 'src/models/caelum/vehicles/period_merchant_ship.obj'
OUTPUT = ROOT / 'src/caelum/data/CaelumHullData.zs'


def stations():
    # Vehicle.face pre-stretches Z for MODELDEF CorrectPixelStretch.
    lines = MESH.read_text(encoding='ascii').splitlines()
    vertices = [tuple(map(float, s.split()[1:])) for s in lines if s.startswith('v ')]
    sections = defaultdict(set)
    deck = []
    sides = defaultdict(int)
    for line in lines:
        if not line.startswith('f '):
            continue
        face = [vertices[int(v.split('/')[0])-1] for v in line.split()[1:]]
        if len(face) != 4:
            continue
        a, b, c, d = face
        if (a[1] == b[1] and c[1] == d[1] and a[2] == b[2] == -64
                and c[2] == d[2] == 0 and b[0] > a[0]):
            deck.append(c[1] / 1.2)
        if a[2] != d[2] or b[2] != c[2] or a[2] >= b[2]:
            continue
        if (a[1] < d[1] and b[1] < c[1] and c[0] < b[0] < 0 and d[0] < a[0] < 0):
            sides[a[2], b[2]] += 1
            for x, z, y in face:
                sections[y].add((z / 1.2, -x))
    if len(sides) != 8 or set(sides.values()) != {10} or len(sections) != 9 or not deck:
        raise ValueError("Hull or deck changed. Inspect the section extraction.")
    profile = [(y, sorted(s)) for y, s in sorted(sections.items())]
    if not all(len(s) == 11 for _, s in profile):
        raise ValueError('Incomplete station')
    return profile, min(deck)


def integrate(pairs):
    return sum((b-a)*(x+y)/2 for (a, x), (b, y) in zip(pairs, pairs[1:]))


def cross_section(station, water):
    curve = []
    for z, half_width in station:
        if z > water:
            if curve:
                last, width = curve[-1]
                curve.append((water, width+(2*half_width-width)*(water-last)/(z-last)))
            break
        curve.append((z, 2*half_width))
    return integrate(curve)


def measure():
    sections, deck = stations()
    source = (ROOT/'src/caelum/core/CaelumPhysicsUnits.zs').read_text(encoding='utf8')
    units = float(re.search(r'MAP_UNITS_PER_METER\s*=\s*([\d.]+)', source)[1])
    keel = min(s[0][0] for _, s in sections)
    limit = round(deck-keel)
    volumes = [integrate([(y, cross_section(s, keel+d)) for y, s in sections])/units**3
               for d in range(limit+1)]
    if not all(a < b for a, b in zip(volumes, volumes[1:])):
        raise ValueError("Nonmonotone displacement")
    # Approximate developed shell, end caps, bottom and planked deck areas.
    lengths = [(y, 2*sum(math.dist(a, b) for a, b in zip(s, s[1:])) + 2*s[0][1])
               for y, s in sections]
    shell = (integrate(lengths) + sum(cross_section(s, s[-1][0]) for y, s in (sections[0], sections[-1])))/units**2
    area = integrate([(y, 2*s[-1][1]) for y, s in sections])/units**2
    print('Length, beam, depth in m', (sections[-1][0]-sections[0][0])/units,
          2*max(s[-1][1] for _, s in sections)/units, limit/units)
    print('Shell and deck in m2', shell, area)
    print('Displacement m3 at mid-depth and deck', volumes[limit//2], volumes[-1])
    return keel, volumes, shell, area


def render():
    keel, volumes, shell, area = measure()
    lines = ['// Generado a partir de las secciones del casco mercante. Volumen en m³.',
             'class CaelumHullData : Object', '{',
             f'    const KEEL_Z={keel:.6f};',
             f'    const LIMIT_MU={len(volumes)-1};',
             f'    const SHELL_M2={shell:.6f};',
             f'    const DECK_M2={area:.6f};',
             '    static double Displacement(double draft)', '    {',
             '        static const double cubic[] = {']
    for i in range(0, len(volumes), 6):
        lines.append('            '+','.join(f'{v:.8f}' for v in volumes[i:i+6])
                     + (',' if i+6 < len(volumes) else ''))
    lines.extend(['        };', '        double depth=Clamp(draft,0.,double(LIMIT_MU));',
                  '        int i=Min(int(depth),LIMIT_MU-1);',
                  '        return cubic[i]+(depth-i)*(cubic[i+1]-cubic[i]);',
                  '    }', '}', ''])
    return '\n'.join(lines).encode('utf8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    output = render()
    if args.check:
        if output != OUTPUT.read_bytes():
            raise SystemExit('Regenerate the ship curve')
    else:
        OUTPUT.write_bytes(output)
