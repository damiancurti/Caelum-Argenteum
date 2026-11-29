"""Exercise the established water checks on every regenerated outdoor water map."""
import argparse
import json
from pathlib import Path
import re
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"assets/validation_atlas_water"))
from audit import inspect,read,textmap


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report",type=Path)
    args=parser.parse_args()
    plans=read(ROOT)
    manifest=json.loads((ROOT/"assets/campaign/ATLAS_LAYOUTS.json").read_bytes())
    previous=ROOT/"assets/campaign"
    with zipfile.ZipFile(previous/"atlas_water_layouts_5_18_33.zip") as original,zipfile.ZipFile(previous/"atlas_dwellings_5_18_41.zip") as changed:
        maps=[key for key in original.namelist() if key.startswith("maps/") and key in changed.namelist()]
        report={}
        for key in maps:
            name=Path(key).stem;sheet=manifest[name]["sheet"]
            new=textmap((ROOT/"src"/key).read_bytes());old=textmap(original.read(key))
            # The separate home audit checks all original actors, their indexes,
            # puzzle approaches and every new portal/start. Keep those actor changes
            # separate from the reference geometry that predates native water.
            pattern=r"\bthing\s*\{[^}]*\}"
            reference=re.sub(pattern,"",old)+"\n"+"\n".join(re.findall(pattern,new))
            report[name]=inspect(reference,new,name,plans[sheet])
            print(name,report[name]["swimmable_components"],flush=True)
    args.report.write_text(json.dumps(report,indent=2)+"\n")


if __name__=="__main__":main()
