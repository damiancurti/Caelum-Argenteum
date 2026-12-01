"""Reconstruct the individual experimental source overlays for the 5.18.57 release."""
import argparse
from pathlib import Path
import re
import subprocess
import tempfile
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
SETS={"scope":["scope"],"distance":["distance"],"contacts":["contacts"],
      "vision":["scope","distance"],"combined":["scope","distance","contacts"]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("game",type=Path);p.add_argument("out",type=Path)
    a=p.parse_args()
    with ZipFile(a.game) as base:
        for label,groups in SETS.items():
            with tempfile.TemporaryDirectory() as tmp:
                stage=Path(tmp)
                for group in groups:
                    patch=HERE/"variants"/(group+".diff")
                    paths=re.findall(r"^--- a/(.+)$",patch.read_text(encoding="utf8"),re.M)
                    for name in paths:
                        file=stage/name;file.parent.mkdir(parents=True,exist_ok=True)
                        if not file.exists():file.write_bytes(base.read(name).replace(b"\r\n",b"\n"))
                    subprocess.run(["git","apply","--no-index","--unidiff-zero","--whitespace=nowarn",str(patch)],cwd=stage,check=True)
                for file in stage.rglob("*.zs"):
                    dest=a.out/label/file.relative_to(stage);dest.parent.mkdir(parents=True,exist_ok=True)
                    dest.write_bytes(file.read_bytes().replace(b"\r\n",b"\n"))
if __name__=="__main__":main()
