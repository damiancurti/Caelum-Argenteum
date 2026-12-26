"""Write the companion art archive read by GZDoom 4.14.2 on Windows."""
import argparse
import re
from pathlib import Path
import os
import tempfile
import zipfile

NAME="caelum_art.pk3"
APPEARANCE="caelum_appearance.pk3"
HEADS=re.compile(r"(?:filter/game-doom/)?models/caelum/(?:players|actions)/(?:tuck/|open/)?(?:hair|head|mane)\d+_")
DIRECTORIES=("graphics/caelum/model_sprites/","graphics/caelum/equipment_illustrations/","models/caelum/actions/","models/caelum/held/","models/caelum/rig/","models/caelum/folktales/")
STAMP=(1980,1,1,0,0,0)


def write_member(archive,name,data):
    info=zipfile.ZipInfo(name,STAMP)
    info.compress_type=zipfile.ZIP_STORED if Path(name).suffix.lower() in (".png",".ogg",".mp3",".jpg",".jpeg") else zipfile.ZIP_DEFLATED
    info.create_system=0
    info.external_attr=0x20
    archive.writestr(info,data,compresslevel=6)


def package_index(name):
    if name.startswith(("models/caelum/portraits/", "graphics/caelum/creator/",
                        "graphics/caelum/model_sprites/head")) or HEADS.match(name):
        return 2
    return int(name.startswith(DIRECTORIES))


def split_dev(source,destination):
    # Check every new archive before publishing any member of the set.
    with tempfile.TemporaryDirectory(dir=destination.parent,prefix=".art-") as folder:
        folder=Path(folder)
        targets=(destination,destination.parent/NAME,destination.parent/APPEARANCE)
        files=[folder/target.name for target in targets]
        with zipfile.ZipFile(source) as original, zipfile.ZipFile(files[0],"x") as runtime, \
                zipfile.ZipFile(files[1],"x") as art, zipfile.ZipFile(files[2],"x") as appearance:
            for item in original.infolist():
                archive=(runtime,art,appearance)[package_index(item.filename)]
                write_member(archive,item.filename,original.read(item))
        for path in files:
            with zipfile.ZipFile(path) as result:
                if result.testzip() is not None:
                    raise ValueError(f"Archive CRC failure in {path}")
        published=[]
        try:
            for i in (1,2,0):
                backup=folder/("previous-"+targets[i].name)
                if targets[i].exists():
                    os.link(targets[i],backup)
                os.replace(files[i],targets[i])
                published.append((i,backup))
        except OSError:
            for i,backup in reversed(published):
                os.replace(targets[i],files[i])
                if backup.exists():
                    os.replace(backup,targets[i])
            raise


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path);p.add_argument("destination",type=Path)
    args=p.parse_args();split_dev(args.source,args.destination)
