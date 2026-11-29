"""Refresh the existing provenance links reached by the edited facial designs, animation specs and exports."""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def refresh():
    source = ROOT / "assets/source/art"
    rows = json.loads((source / "bestiary_portraits_980/DESIGN.json").read_bytes())[
        "species"
    ].values()
    changed = {
        ROOT / row[key]
        for row in rows
        for key in ("design", "original_design")
        if key in row
    }
    families = {p.parent for p in changed} | {source / "pombero_461"}
    changed.update(f / k for f in families for k in ("ANIMATION.json", "EXPORT.json"))
    files = sorted(
        {
            p
            for pattern in (
                "*/ANIMATION.json",
                "*/EXPORT.json",
                "regional_gallery_*/INVENTORY.json",
                "regional_gallery_*/PROVENANCE.json",
            )
            for p in source.glob(pattern)
        }
    )
    for _ in range(len(files)):
        reached = len(changed)
        wrote = False
        for p in files:
            data = p.read_text(encoding="utf-8")
            original = data
            record = json.loads(data)
            for key in ("source_sha256", "reused_source_sha256"):
                refs = record.get(key, {})
                if not isinstance(refs, dict):
                    continue
                for link, prior in refs.items():
                    target = ROOT / link.replace("\\", "/")
                    if not target.is_file():
                        target = p.parent / link
                    if target not in changed or not target.is_file():
                        continue
                    changed.add(p)
                    digest = hashlib.sha256(target.read_bytes()).hexdigest()
                    if digest != prior:
                        field = json.dumps(link, ensure_ascii=False) + ": "
                        data = data.replace(
                            field + json.dumps(prior), field + json.dumps(digest)
                        )
            if data != original:
                p.write_bytes(data.encode())
                wrote = True
        if not wrote and len(changed) == reached:
            return
    raise ValueError("Cycle in source digest references")


if __name__ == "__main__":
    refresh()
