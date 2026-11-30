"""Build street joinery and finite native roof slabs for the atlas footprints."""
import json
from pathlib import Path
from shapely import set_precision, union_all
from shapely.geometry import LineString,Point,Polygon
from shapely.geometry.polygon import orient

ROOT=Path(__file__).resolve().parents[2]
HOUSE=json.loads((ROOT/"assets/map06_port/INTERIORS.json").read_bytes())
TAGS={"room":231,"window":232,"doorway":233}


def partition(block, routes, outdoors=None, barriers=None, hard_out=None, aprons=None, detached=None, recovered=None):
    """Fit one usable entrance to each habitable component of the footprint."""
    def components(g):
        if g.geom_type=="Polygon":
            if not g.is_empty:yield g
        elif hasattr(g,"geoms"):
            for part in g.geoms:yield from components(part)
    inner=block.buffer(-.45,join_style="mitre")
    if detached is not None and inner.is_empty:
        # GEOS can collapse a wide rectangle when this inset is computed on
        # the 1/32 m grid. Retain the authored exterior and calculate the
        # failed inset at full precision before snapping the finished map.
        if recovered is not None:
            detached=recovered
        block=set_precision(block,0)
        inner=block.buffer(-.45,join_style="mitre")
    if barriers is not None and not barriers.is_empty:inner=inner.difference(barriers)
    rooms=[p for p in components(inner) if p.area>=8]
    if block.area<20 or not rooms:return {"wall":block},[],[]
    edges=[]
    perimeter=list(orient(block,sign=-1).exterior.coords)
    for a,b in zip(perimeter,perimeter[1:]):
        line=LineString([a,b])
        if line.length<3.2:continue
        dx,dy=(b[0]-a[0])/line.length,(b[1]-a[1])/line.length
        mid=line.interpolate(.5,normalized=True)
        edges.append((mid.distance(routes),-line.length,mid.x,mid.y,dx,dy))
    edges.sort()
    def rectangle(x,y,dx,dy,half,lower,upper):
        return Polygon([(x+dx*t+dy*s,y+dy*t-dx*s) for t,s in ((-half,lower),(-half,upper),(half,upper),(half,lower))])
    kept=[];doors=[];hinges=[]
    for room in rooms:
        choice=None
        # Confined plots can use a short approach; mined districts sometimes
        # need a cut in the rock between the door and the nearest open ground.
        for depth,cut in ((1.8,False),(1.15,False),(1.15,True)):
            if cut and (hard_out is None or aprons is None):continue
            for fraction in (0,-.22,.22,-.36,.36):
                for _,neg,cx,cy,dx,dy in edges:
                    if (-neg)*(.5-abs(fraction))<1.15:continue
                    x=cx+dx*(-neg)*fraction;y=cy+dy*(-neg)*fraction
                    if not room.covers(rectangle(x,y,dx,dy,.88,.52,depth)):continue
                    approach=rectangle(x,y,dx,dy,1.03,-2.6,-.04)
                    if outdoors is not None and not outdoors.covers(approach):
                        if not cut or not hard_out.covers(approach):continue
                        from shapely.ops import nearest_points
                        start=Point(x-2.1*dy,y+2.1*dx)
                        step=nearest_points(start,outdoors.context.buffer(-1.1))[1]
                        if step.is_empty:continue
                        path=LineString([start,step]).buffer(.95,cap_style="round")
                        if not hard_out.covers(path):continue
                        aprons.append(rectangle(x,y,dx,dy,1.03,-2.6,.10).union(path))
                    choice=x,y,dx,dy;break
                if choice:break
            if choice:break
        if choice:
            x,y,dx,dy=choice
            doors.append(rectangle(x,y,dx,dy,1.04,-.65,1.25))
            hinges.append((x+dx,y+dy,-dx,-dy));kept.append(room)
    if not kept:return {"wall":block},[],[]
    interior=union_all(kept);rim=block.difference(interior);door=rim.intersection(union_all(doors))
    windows=[];samples=[]
    def street_view(x,y,tx,ty,half):
        # Leave the glazed width clear on the street side. A slit facing the
        # neighbouring solid wall would provide no view.
        reveal=rectangle(x,y,tx,ty,half,-1.15,-.04)
        return outdoors is None or outdoors.covers(reveal) or any(p.covers(reveal) for p in (aprons or []))
    for _,neg,cx,cy,tx,ty in edges:
        length=-neg
        if length<5:continue
        offsets=[0] if length<12 else [-length*.28,length*.28]
        if length>=25:offsets.append(0)
        for offset in offsets:
            x,y=cx+offset*tx,cy+offset*ty
            if not interior.covers(Point(x+ty,y-tx)) or not street_view(x,y,tx,ty,1.04):continue
            if door.distance(Point(x,y))<2.2:continue
            pair=[rectangle(x+j*tx,y+j*ty,tx,ty,.48,-.65,1.25) for j in (-.53,.53)]
            part=rim.intersection(union_all(pair))
            if part.area<.35:continue
            windows.append(part);samples.append((x+.53*tx,y+.53*ty,ty,-tx))
    for room in kept:
        if any(room.distance(Point(x+nx,y+ny))<.05 for x,y,nx,ny in samples):continue
        ring=list(orient(block,sign=-1).exterior.coords)
        for a,b in sorted(zip(ring,ring[1:]),key=lambda edge:-LineString(edge).length):
            line=LineString([a,b])
            if line.length<1:continue
            tx=(b[0]-a[0])/line.length;ty=(b[1]-a[1])/line.length
            fitted=False
            for fraction in (.5,.25,.75,.1,.9,.375,.625):
                q=line.interpolate(fraction,normalized=True)
                if not room.covers(Point(q.x+ty*.6,q.y-tx*.6)) or door.distance(q)<.55:continue
                if not street_view(q.x,q.y,tx,ty,.32):
                    if hard_out is None or aprons is None or not hard_out.covers(rectangle(q.x,q.y,tx,ty,.35,-1.25,-.04)):continue
                    aprons.append(rectangle(q.x,q.y,tx,ty,.38,-1.3,.06))
                window=rectangle(q.x,q.y,tx,ty,.32,-.6,.8).intersection(rim)
                if window.area<.08:continue
                windows.append(window);samples.append((q.x,q.y,ty,-tx));fitted=True;break
            if fitted:break
    if detached is not None:
        detached.extend(zip(kept,hinges))
        return {"wall":block},[],samples
    glass=union_all(windows)
    return {"wall":rim.difference(union_all([door,glass])),"room":interior,"doorway":door,"window":glass},hinges,samples


def append_native(used, doors, plan, roof, wall, lines, sides, sectors, vertex):
    # Control sectors stay outside the authored map. A solid wooden panel
    # retracts into its sill and returns after the native door delay.
    side_count = max(1, int((2 * len(doors) + 2) ** .5) + 1)
    origin_x = plan["width"] / 2 + 2
    origin_y = -plan["height"] / 2 + 4
    cursor = 0
    def slab(target, bottom, top, material, sector_id=0):
        nonlocal cursor
        xx = origin_x + cursor % side_count * 2
        yy = origin_y + cursor // side_count * 2
        cursor += 1
        sector = len(sectors)
        sectors.append(f'sector {{ id={sector_id}; heightfloor={bottom}; heightceiling={top}; texturefloor="CMWD01"; textureceiling="{roof}"; lightlevel=168; }}')
        points = [(xx, yy), (xx, yy+1), (xx+1, yy+1), (xx+1, yy)]
        for i, (a,b) in enumerate(zip(points, points[1:]+points[:1])):
            face = len(sides)
            sides.append(f'sidedef {{ sector={sector}; texturemiddle="{material}"; }}')
            # Give the outside of each control cell a real map sector. An
            # isolated one-sided control can otherwise acquire a playable
            # subsector in GZDoom's BSP on the large atlas maps.
            sides.append('sidedef { sector=0; texturemiddle="-"; }')
            special = f'special=160; arg0={target}; arg1=1; arg3=255;' if i==0 else ""
            lines.append(f'linedef {{ v1={vertex(a)}; v2={vertex(b)}; sidefront={face}; sideback={face+1}; twosided=true; blocking=true; {special} }}')
    for role,base in (("room",HOUSE["headroom"]),("window",HOUSE["window_head"])):
        if role in used:
            slab(TAGS[role],base,HOUSE["height"],wall)
    for i in range(len(doors)):
        slab(13000+i,120,HOUSE["height"],wall)
        slab(13000+i,0,120,"CAPODR",12000+i)
