"""Select original atlas geometry for visited maps in a GZDoom hub save."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import tempfile
import zipfile

LEGACY=Path(__file__).parent/"assets/campaign/atlas_layouts_5_18_22.zip"


def textmap_md5(wad):
    if wad[:4]!=b"PWAD":raise ValueError("Expected an atlas PWAD")
    count,offset=struct.unpack_from("<II",wad,4)
    for i in range(count):
        start,length,name=struct.unpack_from("<II8s",wad,offset+16*i)
        if name.rstrip(b"\0")==b"TEXTMAP":
            return hashlib.md5(wad[start:start+length]).hexdigest()
    raise ValueError("Missing native TEXTMAP")


def overlay_for(save,game,cache):
    selected=[]
    with zipfile.ZipFile(save) as slot,zipfile.ZipFile(LEGACY) as prior,zipfile.ZipFile(game) as current:
        old_hashes=json.loads(prior.read("checksums.json"))
        for entry in slot.namelist():
            if not entry.lower().endswith(".map.json"):continue
            name=entry[:-9].upper()
            if name not in old_hashes:continue
            digest=bytes(json.loads(slot.read(entry))["checksum"]).hex()
            member=f"maps/{name}.wad"
            if textmap_md5(current.read(member))==digest:continue
            if digest!=old_hashes[name]:
                raise ValueError(f"{name}: unknown atlas geometry {digest}. Open this save with its original release.")
            selected.append(member)
        if not selected:return None
        selected.sort()
        key=hashlib.sha256("".join(old_hashes[Path(x).stem] for x in selected).encode()).hexdigest()
        directory=cache/key
        directory.mkdir(parents=True,exist_ok=True);output=directory/"atlas_legacy.pk3"
        if output.is_file():
            with zipfile.ZipFile(output) as existing:
                if existing.namelist()==selected and all(textmap_md5(existing.read(k))==old_hashes[Path(k).stem] for k in selected):return output
        with tempfile.NamedTemporaryFile(dir=directory,delete=False) as temp:temporary=Path(temp.name)
        try:
            with zipfile.ZipFile(temporary,"w") as target:
                for member in selected:
                    data=prior.read(member)
                    if textmap_md5(data)!=old_hashes[Path(member).stem]:raise ValueError(f"Invalid archived map {member}")
                    target.writestr(zipfile.ZipInfo(member,(1980,1,1,0,0,0)),data,compress_type=zipfile.ZIP_DEFLATED)
            os.replace(temporary,output)
        finally:
            if temporary.exists():temporary.unlink()
        return output


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("save","game","cache"):parser.add_argument(key,type=Path)
    args=parser.parse_args()
    result=overlay_for(args.save,args.game,args.cache)
    if result:print(result.resolve())
