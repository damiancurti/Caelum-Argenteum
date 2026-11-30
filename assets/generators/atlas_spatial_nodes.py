"""Bake range-safe GZDoom GL nodes for large atlas sheets without changing their TEXTMAP."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import subprocess
import tempfile
import zlib

DIRECTORY = Path(__file__).resolve().parents[1] / "campaign" / "spatial_nodes"
INDEX = DIRECTORY / "index.json"
FIXED = 1 << 16
LEAF = 1 << 31
SCALE = 4
NODE = struct.Struct("<4i8hII")
INDEX_DATA = json.loads(INDEX.read_bytes())


class UnsafePartition(ValueError):
    """A divider cannot serve every point that can reach it with signed 16.16 arithmetic."""


def shipped_nodes(name, textmap, index=None, directory=DIRECTORY):
    entry = (INDEX_DATA["maps"] if index is None else index).get(name)
    if entry is None:
        return None
    if hashlib.sha256(textmap).hexdigest() != entry["textmap_sha256"]:
        raise ValueError(f"{name}: TEXTMAP changed. Rebuild its spatial nodes with {Path(__file__).name}.")
    nodes = (directory / (name + ".znodes")).read_bytes()
    if hashlib.sha256(nodes).hexdigest() != entry["nodes_sha256"]:
        raise ValueError(f"{name}: spatial nodes differ from their recorded digest")
    return nodes


def restore_selector():
    names = sorted(INDEX_DATA["maps"])
    return (' static clearscope bool HasSpatialNodes(String mapName) { return '
            + ' || '.join(f'mapName=="{name}"' for name in names) + '; }\n')


def clip(polygon, origin, direction, side):
    """Clip the reachable region to a child half-plane, retaining points on the divider."""
    x, y = origin
    dx, dy = direction
    result = []
    a = polygon[-1]
    for b in polygon:
        da = dx * (a[1] - y) - dy * (a[0] - x)
        db = dx * (b[1] - y) - dy * (b[0] - x)
        if (da < 0 < db) or (db < 0 < da):
            fraction = da / (da - db)
            result.append((a[0] + fraction * (b[0] - a[0]), a[1] + fraction * (b[1] - a[1])))
        inside = db >= 0 if side else db <= 0
        if inside:
            result.append(b)
        a = b
    return result


def reachable_origin(node, region):
    """Keep both subtractions in GZDoom 4.14.2 R_PointOnSide within signed 16.16 range."""
    low, high = -math.inf, math.inf
    for axis, (origin, delta) in enumerate(zip(node[:2], node[2:4])):
        values = [p[axis] for p in region]
        lo = max(-32767, max(values) - 32760) * FIXED
        hi = min(32767, min(values) + 32760) * FIXED
        if delta:
            a, b = sorted(((lo - origin) / delta, (hi - origin) / delta))
            low, high = max(low, a), min(high, b)
        elif not lo <= origin <= hi:
            raise UnsafePartition("This divider needs another ZDBSP partition setting")
    # Only move by an exact lattice step along the same plane.
    steps = math.gcd(abs(node[2]), abs(node[3]))
    first, last = math.ceil(low * steps), math.floor(high * steps)
    if first > last:
        raise UnsafePartition("No reachable fixed-point origin on this divider")
    step = max(first, min(last, 0))
    return tuple(node[i] + step * (node[i+2] // steps) for i in (0, 1))


def restore_scale(raw, bounds, refine_short):
    if raw[:4] != b"XGL3":
        raise ValueError("Expected uncompressed GL nodes with fixed-point partition coordinates")
    buf = bytearray(raw)
    _, added = struct.unpack_from("<II", buf, 4)
    offset = 12
    for _ in range(added):
        x, y = struct.unpack_from("<ii", buf, offset)
        struct.pack_into("<ii", buf, offset, x * SCALE, y * SCALE)
        offset += 8
    subsectors, = struct.unpack_from("<I", buf, offset)
    offset += 4 + 4 * subsectors
    segments, = struct.unpack_from("<I", buf, offset)
    offset += 4 + 13 * segments
    count, = struct.unpack_from("<I", buf, offset)
    start = offset + 4
    if start + count * NODE.size != len(buf):
        raise ValueError("Unexpected ZDBSP node directory")

    def visit(index, region):
        if index & LEAF:
            return
        offset = start + index * NODE.size
        node = list(NODE.unpack_from(buf, offset))
        node[0] *= SCALE
        node[1] *= SCALE
        origin = (node[0] / FIXED, node[1] / FIXED)
        direction = (node[2] / FIXED, node[3] / FIXED)
        if region:
            node[0], node[1] = reachable_origin(node, region)
        if refine_short:
            # DMulScale discards the low 32 product bits. Increase small
            # directions exactly along their plane to retain sub-unit edges.
            magnitude = max(abs(node[2]), abs(node[3]))
            shift = max(0, ((8192 * FIXED) // magnitude).bit_length() - 1)
            node[2] <<= shift
            node[3] <<= shift
        # An outward-rounded box in reduced units also encloses the original segs.
        node[4:12] = [max(-32768, min(32767, value * SCALE)) for value in node[4:12]]
        NODE.pack_into(buf, offset, *node)
        for side, child in enumerate(node[-2:]):
            visit(child, clip(region, origin, direction, side) if region else [])

    left, bottom, right, top = bounds
    visit(count-1, [(left,bottom), (left,top), (right,top), (right,bottom)])
    return b"ZGL3" + zlib.compress(buf[4:], 9)


def lumps(wad):
    magic, count, end = struct.unpack_from("<4sII", wad)
    if magic != b"PWAD":
        raise ValueError("Expected a map WAD")
    result = {}
    for i in range(count):
        pos, size, name = struct.unpack_from("<II8s", wad, end + i * 16)
        result[name.rstrip(b"\0").decode()] = wad[pos:pos+size]
    return result


def bake(path, compiler):
    if hashlib.sha256(compiler.read_bytes()).hexdigest() != INDEX_DATA["compiler"]["sha256"]:
        raise ValueError(f"Use the recorded ZDBSP binary from {INDEX_DATA['compiler']['url']}")
    source = lumps(path.read_bytes())["TEXTMAP"]
    vertices = re.findall(rb"vertex\s*\{\s*x=(-?\d+);\s*y=(-?\d+);", source)
    xs, ys = zip(*[(int(x), int(y)) for x,y in vertices])
    bounds = min(xs), min(ys), max(xs), max(ys)
    scaled = re.sub(rb"(\b[xy]=)(-?\d+);",
                    lambda m: m[1] + str(int(m[2])/SCALE).encode() + b";", source)
    name = path.stem.upper()
    entry = INDEX_DATA["maps"].setdefault(name, {})
    refine_short = entry.get("refine_short_dividers", False)
    with tempfile.TemporaryDirectory() as tmp:
        work, output = Path(tmp) / "input.wad", Path(tmp) / "output.wad"
        end = len(scaled) + 12
        directory = b"".join(struct.pack("<II8s", pos, size, label) for pos,size,label in
                             ((12,0,name.encode()), (12,len(scaled),b"TEXTMAP"), (end,0,b"ENDMAP")))
        work.write_bytes(struct.pack("<4sII", b"PWAD", 3, end) + scaled + directory)
        # Different splitters can yield the same geometry. Accept the first
        # complete tree whose dividers pass the signed-range proof.
        partitions = (32, 16, 64, 96, 128, 24, 48, 8, 256)
        settings = ((p,d,s) for d,s in ((16,8),(0,8),(64,8),(4,2),(32,32),(128,2),(2,32))
                    for p in partitions)
        for candidates,diagonal,cost in settings:
            subprocess.run([compiler, "-q", "-X", "-g", f"-p{candidates}", f"-d{diagonal}", f"-s{cost}", "-o", output, work],
                           check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            try:
                nodes = restore_scale(lumps(output.read_bytes())["ZNODES"], bounds, refine_short)
                break
            except UnsafePartition:
                continue
        else:
            raise UnsafePartition(f"{name}: no range-safe partition was found")
    (DIRECTORY / (name + ".znodes")).write_bytes(nodes)
    entry.update(textmap_sha256=hashlib.sha256(source).hexdigest(),
                 nodes_sha256=hashlib.sha256(nodes).hexdigest())
    INDEX.write_text(json.dumps(INDEX_DATA, indent=2) + "\n", encoding="utf8", newline="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("map", type=Path)
    parser.add_argument("zdbsp", type=Path, help="Pinned offline compiler, used only when rebaking a changed map")
    args = parser.parse_args()
    bake(args.map, args.zdbsp.resolve())
