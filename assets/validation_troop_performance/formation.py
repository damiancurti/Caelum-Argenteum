"""Build an eight-tier enclosed stand so every real defender stays in the measured frame."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"assets/validation_v5_18_27"))
from exhibit import make_wad


def arena():
    edges = [-1050, -250, -160, -70, 20, 110, 200, 290, 380, 700]
    rows = ['namespace="ZDoom";']
    for y in edges:
        for x in (-850,850):
            rows.append(f'vertex {{x={x};y={y};}}')
    side = 0
    def line(a,b,front,back=None):
        nonlocal side
        rows.append(f'sidedef {{sector={front};texturemiddle="CMWD01";texturebottom="CMWD01";}}'
                    if back is None else f'sidedef {{sector={front};texturebottom="CMWD01";}}')
        flags = "blocking=true;"
        if back is not None:
            rows.append(f'sidedef {{sector={back};texturebottom="CMWD01";}}')
            flags = f"twosided=true;sideback={side+1};"
        rows.append(f'linedef {{v1={a};v2={b};sidefront={side};{flags}}}')
        side += 1 + int(back is not None)
    for i in range(len(edges)-1):
        rows.append(f'sector {{heightfloor={max(0,i-1)*84};heightceiling=1024;lightlevel=224;'
                    'texturefloor="CMGR02";textureceiling="CMWD01";}')
        line(2*i,2*i+2,i)
        line(2*i+3,2*i+1,i)
        line(2*i+1,2*i,i,i-1 if i else None)
    line(2*(len(edges)-1),2*len(edges)-1,len(edges)-2)
    rows.append('thing {type=1;x=0;y=-920;angle=90;skill1=true;skill2=true;skill3=true;skill4=true;skill5=true;single=true;}')
    # Embedded WAD marker and lump name must both match this isolated test map.
    return make_wad("\n".join(rows)).replace(b"FAUNARIO", b"TRPFORM\0")
