"""Exercise the author terminal's house shortcuts and verify each generated launch command."""
import argparse
from contextlib import redirect_stdout
import importlib.util
import io
import json
from pathlib import Path
import sys
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game",type=Path)
    args = parser.parse_args()
    module_path = ROOT/"assets/validation_v5_18_22/review_atlas.py"
    spec = importlib.util.spec_from_file_location("review_atlas",module_path)
    menu = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(menu)
    visits = json.loads((ROOT/"assets/validation_regional_doors/visits.json").read_bytes())
    visits.update(json.loads((ROOT/"assets/validation_atlas_dwellings/visits.json").read_bytes()))
    with zipfile.ZipFile(args.game) as packed:
        visits={n:v for n,v in visits.items() if f'maps/UH{int(n):02}{v["unit"]:03}.wad' in packed.namelist()}
    pending = list(visits)
    def check_launch(argv, **kwargs):
        sheet = pending.pop(0)
        row = visits[sheet]
        assert "-nosound" in argv
        assert argv[argv.index("+map")+1] == row["map"]
        with zipfile.ZipFile(argv[argv.index("-file")+1]) as fixture:
            assert b"CA956StreetView" in fixture.read("MAPINFO")
            assert b"door956_view" in fixture.read("ZSCRIPT")
        cfg = Path(argv[argv.index("+exec")+1]).read_text().split("; ")
        assert "netevent urban952_seed" in cfg
        assert cfg[-1].strip() == f'netevent door956_view {row["unit"]} {row["distance"]} {row.get("turn",0)}'
        return 0
    inputs = ["barrio lista","barrio",*[f"barrio {n}" for n in visits if n!="3"],"salir"]
    with patch.object(sys,"argv",[str(module_path),"--game",str(args.game)]),          patch("builtins.input",side_effect=inputs), patch.object(menu.subprocess,"call",side_effect=check_launch),          redirect_stdout(io.StringIO()) as console:
        menu.main()
    assert not pending,pending
    for row in visits.values():
        assert f'vivienda {row["unit"]}' in console.getvalue()
    print(f"Author terminal listed and dispatched {len(visits)} house street visits.")


if __name__ == "__main__":
    main()
