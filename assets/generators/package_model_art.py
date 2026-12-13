"""Write the companion art archive read by GZDoom 4.14.2 on Windows."""
import argparse
from pathlib import Path
import os
import tempfile
import zipfile

NAME="caelum_art.pk3"
DIRECTORIES=("graphics/caelum/model_sprites/","graphics/caelum/equipment_illustrations/","models/caelum/actions/","models/caelum/held/")
STAMP=(1980,1,1,0,0,0)


def write_member(archive,name,data):
    info=zipfile.ZipInfo(name,STAMP)
    info.compress_type=zipfile.ZIP_STORED if Path(name).suffix.lower() in (".png",".ogg",".mp3",".jpg",".jpeg") else zipfile.ZIP_DEFLATED
    info.create_system=0
    info.external_attr=0x20
    archive.writestr(info,data,compresslevel=6)


def split_dev(source,destination):
    # Both archives are built and verified before the existing files are
    # replaced. A private rollback copy protects the companion during a retry.
    with tempfile.TemporaryDirectory(dir=destination.parent,prefix=".art-") as folder:
        folder=Path(folder)
        main,extra=folder/"runtime.pk3",folder/NAME
        with zipfile.ZipFile(source) as original,zipfile.ZipFile(main,"x") as runtime,zipfile.ZipFile(extra,"x") as art:
            for item in original.infolist():
                write_member(art if item.filename.startswith(DIRECTORIES) else runtime,item.filename,original.read(item))
        for path in (main,extra):
            with zipfile.ZipFile(path) as result:
                if result.testzip() is not None:
                    raise ValueError(f"Archive CRC failure in {path}")
        side=destination.parent/NAME
        backup=folder/"previous-art.pk3"
        if side.exists():
            os.link(side,backup)
        os.replace(extra,side)
        try:
            os.replace(main,destination)
        except OSError:
            if backup.exists():
                os.replace(backup,side)
            else:
                side.rename(extra)
            raise


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path);p.add_argument("destination",type=Path)
    args=p.parse_args();split_dev(args.source,args.destination)
