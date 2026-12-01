"""Check within-tic occlusion changes, contact edges and seeded invisible-target sight."""
import argparse
from pathlib import Path
import re
import struct
import sys
from zipfile import ZipFile, ZipInfo

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"validation_siege_queries"))
from regress import native

def room():
    text='namespace="ZDoom";\n'
    for x,y in ((-512,-512),(0,-512),(512,-512),(512,512),(0,512),(-512,512)):
        text+=f'vertex{{x={x};y={y};}}\n'
    for sector in range(2):
        text+='sector{heightfloor=0;heightceiling=256;texturefloor="CVCI06";textureceiling="CVCI06";lightlevel=255;}\n'
        text+=f'sidedef{{sector={sector};texturemiddle="CMST01";}}\n'
    for a,b,sector in ((1,0,0),(2,1,1),(3,2,1),(4,3,1),(5,4,0),(0,5,0)):
        text+=f'linedef{{v1={a};v2={b};sidefront={sector};blocking=true;}}\n'
    text+='linedef{v1=1;v2=4;sidefront=1;sideback=0;twosided=true;}\n'
    text+='thing{x=-320;y=-320;type=1;skill1=true;skill2=true;skill3=true;skill4=true;skill5=true;single=true;coop=true;}\n'
    data=bytearray();directory=bytearray()
    for k,v in (("MAP01",b""),("TEXTMAP",text.encode()),("ENDMAP",b"")):
        directory+=struct.pack("<ii8s",12+len(data),len(v),k.encode());data+=v
    return struct.pack("<4sii",b"PWAD",3,12+len(data))+data+directory

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("game",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--candidate-overlay",type=Path)
    a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    fixture=out/"sight.pk3"
    with ZipFile(fixture,"x") as z:
        z.writestr(ZipInfo("ZSCRIPT"),'version "4.14.2"\n'+(HERE/"sight-regression.zs").read_text(encoding="utf8"))
        z.writestr(ZipInfo("MAPINFO"),'gameinfo {AddEventHandlers="SightFollowup"}\nmap CA1012S "Sight checks" {}')
        z.writestr(ZipInfo("maps/CA1012S.wad"),room())
    addons=[a.candidate_overlay.resolve()] if a.candidate_overlay else []
    native(a.game.resolve(),out/"native",addons+[fixture],["+map","CA1012S"],"netevent ca1012_sight; wait 10",r"^SIGHT1012 RESULT passes=7 failures=0$")
    text=(out/"native/engine.log").read_text(encoding="utf8",errors="replace")
    trace=re.search(r"^SIGHT1012 RANDOM ([01]{256})$",text,re.M)
    if not trace or len(set(trace[1][1::2]))!=2:raise ValueError("Missing stochastic sight trace")
    (out/"rng.txt").write_text(trace[1]+"\n",encoding="utf8")
    print("Seven checks passed; 128 paired native and scripted observations recorded.")

if __name__=="__main__":main()
