"""Sample the playable map bounds for accidental references to off-map control sectors."""
import argparse
import json
import re
import struct
import sys
import zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"assets/validation_v5_18_22"))
from run_layouts import run


def probe(game,out,maps):
    dimensions=json.loads((ROOT/'assets/campaign/ATLAS_LAYOUTS.json').read_bytes())
    code=['version "4.14.2"','class AtlasHouseBoundsProbe : EventHandler { override void NetworkProcess(ConsoleEvent e) {',
          'if(e.Name!="house_bounds")return;int width=0,height=0,first=0;']
    with zipfile.ZipFile(game) as data:
        for name in maps:
            raw=data.read('maps/'+name+'.wad');end=struct.unpack_from('<I',raw,8)[0]
            sectors=re.findall(r'(?m)^sector \{ ([^}]+)',raw[12:end].decode())
            first=next((i for i,s in enumerate(sectors) if 'lightlevel=168;' in s or 'heightfloor=-16; heightceiling=144;' in s),len(sectors))
            w,h=dimensions[name]['metres']
            code.append(f'if(level.MapName=="{name}"){{width={w*32};height={h*32};first={first};}}')
    code+=['if(width<=0)return;int bad=0;', 'for(int i=0;i<192;i++)for(int j=0;j<192;j++){',
           'vector2 point=((i+.41)*width/192.-width*.5,(j+.57)*height/192.-height*.5);',
           'let sector=level.PointInSector(point);if(sector==null || sector.Index()>=first)bad++;}',
           'Console.Printf("HOUSE941 BOUNDS %s failed=%d samples=36864",level.MapName,bad);}}']
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('ZSCRIPT','\n'.join(code));z.writestr('MAPINFO','gameinfo {AddEventHandlers="AtlasHouseBoundsProbe"}')


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("game",type=Path);ap.add_argument("out",type=Path)
    ap.add_argument("--maps",nargs="+");ap.add_argument("--overlay",type=Path,action="append",default=[])
    args=ap.parse_args();game=args.game.resolve();out=args.out.resolve();out.mkdir(exist_ok=True,parents=True)
    maps=args.maps or list(json.loads((ROOT/'assets/campaign/ATLAS_LAYOUTS.json').read_bytes()))
    check=out/'bounds.pk3';probe(game,check,maps);records={}
    for i in range(0,len(maps),12):
        group=maps[i:i+12];commands='; '.join((f'map {n}; ' if j else '')+'wait 18; netevent house_bounds; wait 4' for j,n in enumerate(group))+'; quit'
        log=run(game,out/group[0],['+map',group[0]],commands,[*(p.resolve() for p in args.overlay),check],timeout=540)
        for name,num in re.findall(r'HOUSE941 BOUNDS (\w+) failed=(\d+)',log):records[name]=int(num)
        (out/'results.json').write_text(json.dumps(records,indent=2)+'\n')
    if len(records)!=len(maps) or any(records.values()):raise SystemExit(1)


if __name__=='__main__':main()
