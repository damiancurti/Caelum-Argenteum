"""Names of former ocular solids integrated into the cranium on the twenty #970 subjects."""
import json
from pathlib import Path
import re

SPECIES = json.loads((Path(__file__).resolve().parents[1] / "source/art/bestiary_eyes_970/DESIGN.json").read_bytes())["species"]


def folded_components(design):
    if SPECIES.get(design.get("catalogue_id")) != "lateral":
        return set()
    labels = [shape.get("name", shape["part"]) for shape in design["shapes"]]
    return {name for name in labels if re.search(r"(?:^|_)(?:eye|iris|pupil)(?:_|$)", name)}
