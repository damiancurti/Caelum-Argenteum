"""Build street joinery and finite native roof slabs for the atlas footprints."""
import json
import math
from pathlib import Path
from shapely import union_all
from shapely.geometry import LineString,Point,Polygon
from shapely.geometry.polygon import orient

ROOT=Path(__file__).resolve().parents[2]
HOUSE=json.loads((ROOT/"assets/map06_port/INTERIORS.json").read_bytes())
TAGS={"room":231,"window":232,"doorway":233}


def partition(block,routes):
    """Return rooms, sills and opaque walls together with their hinge positions."""
    interior=block.buffer(-.45,join_style="mitre")
    if interior.is_empty or interior.area<8 or block.area<20:return {"wall":block},None,[]
    ring=list(orient(block,sign=-1).exterior.coords)
    edges=[]
    for a,b in zip(ring,ring[1:]):
        line=LineString([a,b])
        if line.length<3.8:continue
        dx,dy=(b[0]-a[0])/line.length,(b[1]-a[1])/line.length
        centre=line.interpolate(.5,normalized=True)
        if not interior.covers(Point(centre.x+dy,centre.y-dx)):continue
        edges.append((centre.distance(routes),-line.length,a,b,centre.x,centre.y,dx,dy))
    if not edges:return {"wall":block},None,[]
    edges.sort()
    rim=block.difference(interior)
    def opening(x,y,dx,dy,half,offset=0):
        x+=dx*offset;y+=dy*offset
        return Polygon([(x+dx*t+dy*s,y+dy*t-dx*s) for t,s in ((-half,-.65),(-half,1.25),(half,1.25),(half,-.65))])
    _,_,_,_,x,y,dx,dy=edges[0]
    door=rim.intersection(opening(x,y,dx,dy,1.04))
    # Clockwise contour: the interior is to the right. A 90-degree clockwise
    # swing clears the street, using the existing native 64 x 120 wooden leaf.
    hinge=(x+dx,y+dy,-dx,-dy)
    windows=[];samples=[]
    for i,(_,length,_,_,cx,cy,tx,ty) in enumerate(edges):
        usable=-length
        if usable<5:continue
        offsets=[0] if i else []
        if usable>=12:offsets=[-usable*.28,usable*.28]
        if usable>=25 and i:offsets.append(0)
        for offset in offsets:
            # A retained stone mullion divides two sight openings.
            window=union_all([opening(cx,cy,tx,ty,.48,offset+j) for j in (-.53,.53)])
            part=rim.intersection(window)
            if part.area<.35:continue
            windows.append(part);samples.append((cx+(offset+.53)*tx,cy+(offset+.53)*ty,ty,-tx))
    glass=union_all(windows)
    return {"wall":rim.difference(union_all([door,glass])),"room":interior,"doorway":door,"window":glass},hinge,samples


def append_native(used,doors,plan,roof,wall,vertices,lines,sides,sectors,things,vertex):
    x=plan["width"]/2+3;y=-plan["height"]/2
    def enclosed(points,sector,middle,special=""):
        for i,(a,b) in enumerate(zip(points,points[1:]+points[:1])):
            face=len(sides);sides.append(f'sidedef {{ sector={sector}; texturemiddle="{middle}"; }}')
            lines.append(f'linedef {{ v1={vertex(a)}; v2={vertex(b)}; sidefront={face}; blocking=true; {special if i==0 else ""} }}')
    for i,(role,base) in enumerate((("room",HOUSE["headroom"]),("window",HOUSE["window_head"]),("doorway",120))):
        if role not in used:continue
        t=len(sectors)
        sectors.append(f'sector {{ heightfloor={base}; heightceiling={HOUSE["height"]}; texturefloor="CMWD01"; textureceiling="{roof}"; lightlevel=168; }}')
        xx=x+i*2
        enclosed([(xx,y),(xx,y+1),(xx+1,y+1),(xx+1,y)],t,wall,f'special=160; arg0={TAGS[role]}; arg1=1; arg3=255;')
    if not doors:return
    x+=8
    columns=math.ceil(math.sqrt(len(doors)));rows=math.ceil(len(doors)/columns)
    outer=len(sectors);inner=outer+1
    for _ in range(2):sectors.append('sector { heightfloor=0; heightceiling=512; texturefloor="CMST02"; textureceiling="F_SKY1"; lightlevel=176; }')
    enclosed([(x,y),(x,y+rows*4+3),(x+columns*4+3,y+rows*4+3),(x+columns*4+3,y)],outer,"-")
    for i,(hx,hy,dx,dy) in enumerate(doors):
        identity=i+1;xx=x+3+i%columns*4;yy=y+3+i//columns*4
        # Texture starts at the hinge. Native midtexture collision ends at the top of the leaf.
        points=[(xx+dx*t-dy*s,yy+dy*t+dx*s) for t,s in ((0,-.06),(0,.06),(2,.06),(2,-.06))]
        for j,(a,b) in enumerate(zip(points,points[1:]+points[:1])):
            face=len(sides)
            for sector in (inner,outer):sides.append(f'sidedef {{ sector={sector}; texturemiddle="CAPODR"; }}')
            special=f'special=1; arg0={identity};' if j==0 else f'special=7; arg0={identity}; arg1=16; arg2=64; arg3=140;'
            lines.append(f'linedef {{ v1={vertex(a)}; v2={vertex(b)}; sidefront={face}; sideback={face+1}; twosided=true; midtex3d=true; dontpegbottom=true; playeruse=true; playeruseback=true; repeatspecial=true; {special} }}')
        things.extend([(9300,xx,yy,identity,(),0),(9301,hx,hy,identity,(),0)])
