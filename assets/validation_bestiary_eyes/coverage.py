"""Classify each catalogue face by its original authored geometry and eye treatment."""
import json
from pathlib import Path


def census(root):
    sources=root/"assets/source/art"
    catalogue=json.loads((root/"assets/bestiary/CATALOGUE.json").read_bytes())["entries"]
    subject_data=json.loads((sources/"bestiary_eyes_970/DESIGN.json").read_bytes())
    cut=set(subject_data["species"])|{"CA-FOLK-053","CA-FOLK-055"}
    designs={"CA-FOLK-006":sources/"pombero_455/DESIGN.json"}
    for config in sources.glob("*/ANIMATION.json"):
        for item in json.loads(config.read_bytes()).get("species",{}).values():
            if isinstance(item,dict) and item.get("catalogue_id") and item.get("design"):
                designs[item["catalogue_id"]]=root/item["design"]
    result={}
    for entry in catalogue:
        key=entry["id"]
        if key in cut:
            style="recessed socket in the original exterior facial surface"
        elif key in ("CA-FOLK-018","CA-FOLK-019"):
            style="shared sculpted humanoid head and eye treatment (#958)"
        else:
            data=json.loads(designs[key].read_bytes())
            shapes=data["shapes"]
            if any(s["kind"]=="face" for s in shapes):
                style="authored facial image projected on a continuous mesh"
            elif any("continuous" in s.get("name","") and "cranium" in s.get("name","") for s in shapes):
                style="painted continuous face and cranium"
            elif key=="CA-FOLK-033" and any("empty" in s.get("name","") for s in shapes):
                style="headless figure with empty collar"
            else:
                raise ValueError(f"Unclassified ocular treatment: {key}")
        result[key]={"name":entry["reference_name"],"treatment":style}
    if len(result)!=58 or len(cut)!=20:
        raise ValueError("Incomplete bestiary census")
    return result
