"""Verified optional byte-range deltas for the three ZIP-based game archives."""
import hashlib
import struct
import subprocess
from zipfile import ZipFile

from build_portable import APPEARANCE, ART_PACK, digest

ARCHIVES = ("caelum_argenteum.ipk3", APPEARANCE, ART_PACK)
HEADER = b"CAD1"
RECORD = struct.Struct("<iI")
LITERAL = -1


def chunks(path):
    """Include local ZIP headers, data descriptors and the central directory."""
    with ZipFile(path) as z:
        offsets = sorted({0, *(entry.header_offset for entry in z.infolist()), z.start_dir})
    with path.open("rb") as source:
        for start, end in zip(offsets, offsets[1:] + [path.stat().st_size]):
            sha = hashlib.sha256()
            remaining = end - start
            while remaining:
                block = source.read(min(remaining, 1024**2))
                if not block:
                    raise ValueError("Truncated input archive")
                sha.update(block)
                remaining -= len(block)
            yield (sha.digest(), end - start), start


def operations(before, after):
    previous = dict(chunks(before))
    last, start, length = LITERAL, 0, 0
    for key, pos in chunks(after):
        old = previous.get(key, LITERAL)
        if length and not (old == last == LITERAL or last >= 0 and last + length == old):
            yield last, start, length
            length = 0
        if not length:
            last, start = old, pos
        length += key[1]
    if length:
        yield last, start, length


def transfer(source, count, consume):
    while count:
        buf = source.read(min(count, 1024**2))
        if not buf:
            raise ValueError("Truncated patch or source")
        consume(buf)
        count -= len(buf)


def build_delta(before, after, directory):
    commands = list(operations(before, after))
    size = len(HEADER) + len(commands) * RECORD.size + sum(n for offset, _, n in commands if offset == LITERAL)
    if size >= after.stat().st_size:
        return None
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"delta-v1-{digest(before)}-{after.name}.bin"
    with path.open("xb") as stream, after.open("rb") as current:
        stream.write(HEADER)
        for offset, start, count in commands:
            stream.write(RECORD.pack(offset, count))
            if offset == LITERAL:
                current.seek(start)
                transfer(current, count, stream.write)
    if size != path.stat().st_size or reconstructed_digest(before, path, after.stat().st_size) != digest(after):
        raise ValueError(f"Delta did not reproduce {after.name}")
    return path


def reconstructed_digest(before, patch, size):
    sha = hashlib.sha256()
    with before.open("rb") as old, patch.open("rb") as stream:
        if stream.read(4) != HEADER:
            raise ValueError("Unknown patch header")
        while size:
            raw = stream.read(RECORD.size)
            if len(raw) != RECORD.size:
                raise ValueError("Missing patch operation")
            offset, length = RECORD.unpack(raw)
            if not 0 < length <= size or offset < LITERAL:
                raise ValueError("Invalid patch operation")
            if offset >= 0:
                old.seek(offset)
            transfer(stream if offset == LITERAL else old, length, sha.update)
            size -= length
        if stream.read(1):
            raise ValueError("Trailing data in patch")
    return sha.hexdigest()


def stage(repo, previous, folder, expected):
    """Only the current stable GitHub assets are eligible as copy sources."""
    root = folder.parent.parent / "differences"
    additions = {}
    for name in ARCHIVES:
        asset = next((a for a in previous["assets"] if a["name"] == name), None)
        if not asset or not asset.get("digest") or asset["digest"] == expected[name][1]:
            continue
        base = root / "previous" / name
        base.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["gh", "release", "download", previous["tag_name"], "--repo", repo,
                        "--pattern", name, "--dir", str(base.parent)], check=True)
        if base.stat().st_size != asset["size"] or "sha256:" + digest(base) != asset["digest"]:
            raise ValueError(f"Previous asset mismatch: {name}")
        delta = build_delta(base, folder / name, root)
        if delta:
            additions[delta.name] = delta
            print(f"{name}: {delta.stat().st_size:,} delta bytes instead of {expected[name][0]:,}")
    return additions
