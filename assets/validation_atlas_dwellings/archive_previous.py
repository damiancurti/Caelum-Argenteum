"""Build or verify the deterministic historical geometry from the previous standalone release."""
import argparse
from pathlib import Path
import hashlib
import json
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from atlas_save_compat import textmap_md5


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous",type=Path)
    parser.add_argument("archive",type=Path)
    parser.add_argument("--overlay",type=Path,help="Also build a local QA overlay containing current maps and the door model")
    args=parser.parse_args()
    manifest=json.loads((ROOT/"assets/campaign/ATLAS_LAYOUTS.json").read_bytes())
    changed={}
    def write(archive,name,blob):
        archive.writestr(zipfile.ZipInfo(name,(1980,1,1,0,0,0)),blob,compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(args.previous) as prev:
        for name,meta in manifest.items():
            member=f"maps/{name}.wad"
            old=prev.read(member)
            current=(ROOT/"src"/member).read_bytes()
            assert hashlib.sha256(current).hexdigest()==meta["sha256"],name
            if current!=old:changed[name]=old
        if args.overlay:
            names=set(prev.namelist())
            with zipfile.ZipFile(args.overlay,"w") as overlay:
                for name in sorted(changed):
                    member=f"maps/{name}.wad";write(overlay,member,(ROOT/"src"/member).read_bytes())
                for home in sorted((ROOT/"src/maps").glob("UH*.wad")):
                    member="maps/"+home.name
                    if member not in names:write(overlay,member,home.read_bytes())
                for member in ("caelum/data/urban_houses.mapinfo","models/caelum/siege/ca_framed_house_door.obj"):
                    write(overlay,member,(ROOT/"src"/member).read_bytes())
                declaration=(ROOT/"src/MODELDEF").read_text('utf8').split("Model CaelumUrbanHousePortal",1)[1].split("}",1)[0]
                write(overlay,"MODELDEF",("Model CaelumUrbanHousePortal"+declaration+"}\n").encode())
    with zipfile.ZipFile(args.archive,"w") as archive:
        checks={name:textmap_md5(changed[name]) for name in sorted(changed)}
        write(archive,"checksums.json",(json.dumps(checks,indent=2)+"\n").encode())
        for name in sorted(changed):write(archive,f"maps/{name}.wad",changed[name])
    print(f"{len(changed)} previous street maps archived.")


if __name__=="__main__":
    main()
