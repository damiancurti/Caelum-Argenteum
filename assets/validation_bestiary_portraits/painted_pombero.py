"""Pin the original #906 painted body material bindings to the new Pombero geometry revision."""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def bind():
    p = ROOT / "assets/source/art/painted_skins_909/SOURCE.json"
    conf = json.loads(p.read_bytes())
    b = conf["surface_binding"]
    path = ROOT / "src" / b["mesh"]
    blob = path.read_bytes()
    if hashlib.sha256(blob).hexdigest() == b["painted"]:
        return
    src = b["from"].encode().ljust(64, b"\0")
    dst = b["to"].encode().ljust(64, b"\0")
    if blob.count(src) != b["surfaces"] or b"portrait.png" not in blob:
        raise ValueError("Unexpected Pombero slots")
    if "previous_geometry" not in b:
        b["previous_geometry"] = {k: b[k] for k in ("original", "painted", "surfaces")}
    edited = blob.replace(src, dst)
    b["original"] = hashlib.sha256(blob).hexdigest()
    b["painted"] = hashlib.sha256(edited).hexdigest()
    p.write_bytes((json.dumps(conf, indent=2) + "\n").encode())
    path.write_bytes(edited)


if __name__ == "__main__":
    bind()
