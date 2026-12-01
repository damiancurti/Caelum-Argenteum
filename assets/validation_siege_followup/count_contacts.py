"""Count clock, contact and exposure calls in an unscored native checkpoint."""
import argparse
from pathlib import Path
import re
import sys
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"validation_siege_queries"))
from run import compare, observer_source, patch_sources

COUNTS=[("ThermalEnvironment","ThermalWorld","Get"),("ThermalRuntime","ThermalRuntime","Stamp"),
        ("ContaminationObject","ContaminationObject","SettleNow"),("ContaminationObject","ContaminationObject","Settle"),
        ("ContaminationState","ContaminationStorage","Value"),("ContaminationState","ContaminationStorage","GetCarrier"),
        ("ContaminationState","ContaminationStorage","TransferNativeParts"),("ContaminationContact","ContaminationContact","Touching"),
        ("ContaminationContact","ContaminationContact","Exchange")]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("game","fixtures","layer","output"):p.add_argument(name,type=Path)
    p.add_argument("label")
    p.add_argument("--sources",type=Path)
    a=p.parse_args()
    specs=[["caelum/survival/Caelum"+file+".zs","Caelum"+owner,method] for file,owner,method in COUNTS]
    sources={} if not a.sources else {f.relative_to(a.sources).as_posix():f.read_text(encoding="utf8") for f in a.sources.rglob("*.zs")}
    compare.FIXTURES=a.fixtures.resolve();compare.DEFAULT_LAYER=a.layer.resolve()
    flags=SimpleNamespace(case="full",state=False,save=False)
    compare.run_case(a.game.resolve(),a.label,"full",1,a.output.resolve(),300,camera_order=[0],
                     patches=lambda r,z:patch_sources(r,z,{},specs,sources,300),
                     observer=lambda s:observer_source(s,flags,{},len(specs)))
    log=(a.output/(a.label+"-full-r1")/"engine.log").read_text(encoding="utf8")
    hits=re.findall(r"^Q1010 (\d+) (\d+)$",log,re.M)
    if len(hits)!=len(specs):raise ValueError("Incomplete contact counter interval")
    for n,v in hits:print(specs[int(n)][1]+"."+specs[int(n)][2],v)

if __name__=="__main__":main()
