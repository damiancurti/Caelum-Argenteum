"""Re-export the eye-affected families and keep their editable and runtime outputs paired."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import importlib
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/"assets/generators"),str(ROOT/"build/atlas-lib")]
MODULES=("beast_men_models","avian_models","basilisco_model","peuchen_model","serpent_models",
         "hybrid_serpent_models","quadruped_models","apparition_models","kasogonaga_model","teju_model")


AQUATIC=("cuero_combat_model","nahuelito_combat_model")


def family(name):
    module=importlib.import_module("generate_"+name)
    files=module.output_files()
    count=0
    aquatic=name in AQUATIC
    for key,data in files.items():
        dest=module.SOURCE/"EXPORT.json" if key=="manifest.json" else module.SOURCE/key if key.startswith("editable/") or "/" not in key else ROOT/"src"/key
        if aquatic and dest.suffix.lower()==".png":continue  # Later authored paint overrides the historical preview palette.
        if dest.is_file() and dest.read_bytes()==data:continue
        if dest.suffix.lower() not in (".json",".obj",".md3",".modeldef"):
            raise ValueError(f"Unexpected change to an original palette or source: {dest}")
        dest.write_bytes(data);count+=1
    print(name,count,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--family",choices=MODULES+AQUATIC)
    args=parser.parse_args()
    if args.family:family(args.family)
    else:
        def run(name):
            subprocess.run([sys.executable,"-B",str(Path(__file__).resolve()),"--family",name],cwd=ROOT,check=True)
        with ThreadPoolExecutor(max_workers=3) as pool:list(pool.map(run,MODULES+AQUATIC))
        for generator in ("generate_bestiary_falls.py", "generate_enemy_attack_motion.py"):
            subprocess.run([sys.executable,"-B",str(ROOT/"assets/generators"/generator)],cwd=ROOT,check=True)
        from refresh_references import refresh
        refresh()
