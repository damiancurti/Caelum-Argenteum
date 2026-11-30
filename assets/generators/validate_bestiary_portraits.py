"""Verify the shipped facial shaders, complete animation census, and editable source provenance for #980."""

import hashlib
import json
from pathlib import Path

from .source_integrity import matches_source_digest


def validate(root):
    errors = []
    try:
        art = root / "assets/source/art/bestiary_portraits_980"
        sources = json.loads((art / "DESIGN.json").read_bytes())["species"]
        proof = json.loads((art / "PROVENANCE.json").read_bytes())
        if len(sources) != 35 or set(sources) != set(proof["portraits"]):
            raise ValueError("Incomplete 35-subject catalogue")
        for rel, expected in proof["inputs"].items():
            if not matches_source_digest(root / rel, expected):
                errors.append("Stale portrait input: " + rel)
        for entry in proof["portraits"].values():
            for rel in (entry["native"], entry["editable"]):
                if (
                    hashlib.sha256((root / rel).read_bytes()).hexdigest()
                    != entry["sha256"]
                ):
                    errors.append("Incorrect painted facial material: " + rel)
        for rel, expected in proof["meshes"].items():
            if (
                hashlib.sha256((root / "src" / rel).read_bytes()).hexdigest()
                != expected
            ):
                errors.append("Stale neutral, attack or fall mesh: " + rel)
    except (OSError, ValueError, KeyError) as e:
        errors.append(str(e))
    return errors
