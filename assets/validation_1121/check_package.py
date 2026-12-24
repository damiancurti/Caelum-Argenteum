"""Check cast skin dependencies and compare the native frame banks to the previous release."""
import argparse
from hashlib import file_digest, sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile
from contextlib import ExitStack

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"assets/generators"))
from character_mesh_frames import read_model


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--old",type=Path,required=True)
    cli.add_argument("--game",type=Path,required=True)
    args=cli.parse_args()
    folder=args.game.parent
    files=json.loads((folder/"DELIVERY.json").read_bytes())["files"]
    for row in files:
        with (folder/row["path"]).open("rb") as handle:
            assert file_digest(handle,"sha256").hexdigest()==row["sha256"],row["path"]
    with ExitStack() as stack:
        old=stack.enter_context(ZipFile(args.old))
        game=stack.enter_context(ZipFile(args.game))
        packs=[game]+[stack.enter_context(ZipFile(folder/name)) for name in ("caelum_art.pk3","caelum_appearance.pk3")]
        index={filename:z for z in packs for filename in z.namelist()}
        ledger=json.loads((ROOT/"assets/source/art/cast_1121/outputs.json").read_bytes())
        for name,digest in ledger.items():
            member=name.removeprefix("src/")
            if member in index:
                assert sha256(index[member].read(member)).hexdigest()==digest,member
            else:
                assert not name.startswith("src/"),name
                assert sha256((ROOT/name).read_bytes()).hexdigest()==digest,name
        models=set()
        skins=set()
        for key in ("resident_models","native_creatures","enemy_attacks","painted_figures","port_troops"):
            file=f"caelum/data/{key}.modeldef"
            source=game.read(file)
            assert source==(ROOT/"src"/file).read_bytes()
            # All actor identities, model scales and sprite frames must match.
            stable=rb"(?m)^\s*(?:Model \w+\s*\{|\s*(?:Scale |FrameIndex )[^{}\n]+)"
            assert re.findall(stable,old.read(file))==re.findall(stable,source),file
            for block in re.findall(r"^Model \w+\s*\{([^}]+)\}",source.decode(),re.M):
                if 'Path "models/caelum/cast"' not in block:continue
                assert 'Skin 0 ' not in block
                for line in block.splitlines():
                    if line.strip().startswith("Path "):base=line.split('"')[1]
                    if line.strip().startswith(("Skin ","Model ")):
                        path=base+"/"+line.split('"')[1]
                        assert path in index,path
                        if line.strip().startswith("Model 0 "):models.add(path)
        frames=0
        for path in models:
            layers=read_model(index[path].read(path))
            for layer in layers:
                assert layer.shader in index,layer.shader
                skins.add(layer.shader)
            frames+=len(layers[0].positions)
        assert len(models)==32 and frames==251,(len(models),frames)
        for path in ("caelum/world/CaelumSewerMaze.zs","caelum/world/CaelumPhysicalHazards.zs","GLDEFS"):
            assert game.read(path)==(ROOT/"src"/path).read_bytes()
        print(f"PASS {len(files)} delivery hashes, {len(models)} models, {len(skins)} skins, {frames} frame slots")


if __name__=="__main__":
    main()
