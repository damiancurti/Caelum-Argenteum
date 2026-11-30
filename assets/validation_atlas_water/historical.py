"""Archive the 5.18.33 pre-water maps and test mixed native hub checksum selection."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from atlas_save_compat import overlay_for, textmap_md5


def write(z,name,data):
    z.writestr(zipfile.ZipInfo(name,(1980,1,1,0,0,0)),data,compress_type=zipfile.ZIP_DEFLATED)


def archive(game,candidate,out,barracas):
    """5.18.30 supplies stable released maps. The 5.18.33 district revision supplies Barracas."""
    with zipfile.ZipFile(game) as release, zipfile.ZipFile(candidate) as current, zipfile.ZipFile(out,"w") as history:
        checksums={}
        for member in sorted(current.namelist()):
            data=barracas.read_bytes() if member=="maps/CABARRAS.wad" else release.read(member)
            if member=="maps/CABARRAS.wad" and hashlib.sha256(data).hexdigest()!="99e8f59437af58bc1e95337ff2435c1c911d6351e3cf58dea2f5722c27828aaa":
                raise ValueError("Expected the released #956 district layout")
            if data==current.read(member):
                raise ValueError(f"Candidate contains an unchanged map: {member}")
            checksums[Path(member).stem]=textmap_md5(data)
            write(history,member,data)
        write(history,"checksums.json",(json.dumps(checksums,indent=2,sort_keys=True)+"\n").encode())


def check(game,candidate,history,out):
    """Exercise the release launcher with current, visited and multi-generation map checksums."""
    out.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(game) as released,zipfile.ZipFile(candidate) as current,zipfile.ZipFile(history) as old:
        pre_water=json.loads(old.read("checksums.json"))
        pre_doors=textmap_md5(released.read("maps/CABARRAS.wad"))
        if pre_doors==pre_water["CABARRAS"]:raise ValueError("Expected two distinct historical streets")
        def select(label,checksums,expected):
            save=out/(label+".zds")
            with zipfile.ZipFile(save,"w") as z:
                for name,digest in checksums.items():
                    write(z,name+".map.json",json.dumps({"checksum":list(bytes.fromhex(digest))}).encode())
            overlay=overlay_for(save,candidate,out/"cache")
            observed={}
            if overlay:
                with zipfile.ZipFile(overlay) as z:
                    observed={Path(n).stem:textmap_md5(z.read(n)) for n in z.namelist()}
                if overlay!=overlay_for(save,candidate,out/"cache"):raise ValueError("Unstable overlay on retry")
            if observed!=expected:raise ValueError(f"{label}: {observed} != {expected}")
            return observed
        name="CAAT19"
        fresh=textmap_md5(current.read(f"maps/{name}.wad"))
        return {
            "all_pre_water_visited":len(select("all",pre_water,pre_water)),
            "current":select("fresh",{name:fresh},{}),
            "published_mixed":select("mixed",{name:fresh,"CABARRAS":pre_doors,"CAAT55":pre_water["CAAT55"]},
                                     {"CABARRAS":pre_doors,"CAAT55":pre_water["CAAT55"]}),
            "post_door_street":select("district",{"CABARRAS":pre_water["CABARRAS"]},{"CABARRAS":pre_water["CABARRAS"]}),
        }


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    modes=p.add_subparsers(dest="mode",required=True)
    save=modes.add_parser("archive")
    for key in ("game","candidate","out","barracas"):save.add_argument(key,type=Path)
    verify=modes.add_parser("check")
    for key in ("game","candidate","history","out"):verify.add_argument(key,type=Path)
    a=p.parse_args()
    if a.mode=="archive":
        archive(a.game,a.candidate,a.out,a.barracas)
    else:
        result=check(a.game,a.candidate,a.history,a.out)
        (a.out/"results.json").write_text(json.dumps(result,indent=2)+"\n")
