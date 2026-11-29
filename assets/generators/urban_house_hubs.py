"""Generate independent urban home hubs from the existing residential footprints (#952)."""
import io
import json
import math
from pathlib import Path

from generate_tarot_justice import append_arena
from PIL import Image, ImageDraw
from shapely import affinity
from shapely.geometry import Point, box
from shapely.geometry.polygon import orient
from shapely.ops import nearest_points
from shapely.prepared import prep

ROOT = Path(__file__).resolve().parents[2]
DATA = json.loads((ROOT/'assets/campaign/URBAN_HOUSES.json').read_bytes())
JUSTICE = json.loads((ROOT/'assets/tarot_justice/ARENA.json').read_bytes())
PORTAL = DATA['portal_editor']
CORE = DATA['core_sheet']
UNITS = DATA['units_per_metre']
START = DATA['return_start']
PLAYERS = (1, 2, 3, 4, 4001, 4002, 4003, 4004)


def residential(plan, block):
    sheet = plan['sheet']
    if sheet in DATA['urban_sheets']:
        return True
    landmark = DATA['residential_landmarks'].get(str(sheet))
    if not landmark:
        return False
    markers = dict(plan['markers'])
    if landmark not in markers:
        return False
    # Different symbols can coincide. A coincident witness still owns its neighbourhood.
    distances = {label:block.distance(Point(xy)) for label,xy in markers.items()}
    return distances[landmark] <= min(distances.values()) + 1e-7


def name(sheet, unit):
    return f'UH{sheet:02d}{unit:03d}'


def xy_at(point, direction, depth, across=0):
    x,y = point
    nx,ny = direction
    return (round(x+depth*nx-across*ny),round(y+depth*ny+across*nx))


def bearing(direction):
    return round(math.degrees(math.atan2(direction[1],direction[0]))) % 360


def landings(area, point, direction, exclusions=()):
    """Reserve eight distinct, physically clear cylinder centres, nearest the door first."""
    clearance = DATA['edge_clearance']
    free = area.buffer(-clearance)
    for x,y,radius in exclusions:
        free=free.difference(Point(x,y).buffer(clearance+radius))
    ready=prep(free)
    outline=prep(area)
    def clear(pos):
        x,y=pos
        return (ready.covers(Point(pos)) and outline.covers(box(x-clearance,y-clearance,x+clearance,y+clearance))
                and all(max(abs(x-fx),abs(y-fy))>=radius+clearance for fx,fy,radius in exclusions))
    def separate(pos,places):
        return all(max(abs(old[0]-pos[0]),abs(old[1]-pos[1]))>=2*clearance for old in places)
    step=DATA['player_spacing']
    candidates=[]
    for depth in range(0,12):
        for across in range(-10,11):
            pos=xy_at(point,direction,DATA['street_landing']+depth*step,across*step)
            if clear(pos):
                candidates.append((math.dist(pos,point),abs(across),pos))
    places=[]
    for _,__,pos in sorted(candidates):
        if separate(pos,places):
            places.append(pos)
            if len(places)==8:
                return places
    # Tight lots may open onto streets running past the door, including behind its plane.
    for ring in range(1,30):
        for a,b in sorted(((a,b) for a in range(-ring,ring+1) for b in range(-ring,ring+1) if max(abs(a),abs(b))==ring),key=lambda ab:abs(ab[0])+abs(ab[1])):
            pos=xy_at(point,direction,DATA['street_landing']+a*step,b*step)
            if clear(pos) and separate(pos,places):
                places.append(pos)
                if len(places)==8:return places
    raise ValueError(f'Eight clear landings unavailable at {point}')


def thing(kind,pos,angle=0,args=(),tid=0):
    params=' '.join(f'arg{i}={int(arg)};' for i,arg in enumerate(args))
    return f'thing {{ type={kind}; x={pos[0]}; y={pos[1]}; angle={angle}; id={tid}; {params} skill1=true; skill2=true; skill3=true; skill4=true; skill5=true; single=true; coop=true; dm=true; }}'


def player_starts(places,direction,entry):
    return [(kind,*p,bearing(direction),(entry,),0) for kind,p in zip(PLAYERS,places)]


def facade(sheet,unit,point,outward,places):
    door=xy_at(point,outward,DATA['portal_offset'])
    return [(PORTAL,*door,bearing(outward),(unit,0,sheet),0),
            *player_starts(places,outward,START+unit)]


def interior(sheet,unit,footprint,origin,inward,materials,services=()):
    from atlas_terrain import wad
    # Entry is the nearest point of the actual inner wall, clear of solid returns.
    anchor=nearest_points(footprint.boundary,Point(origin))[0]
    point=(anchor.x,anchor.y)
    # Preserve the plan outline. Small independent rooms need sufficient floor
    # to admit all supported co-op players and at least one piece of furniture.
    for attempt in range(12):
        scale=1.22**attempt
        floor=affinity.scale(footprint,xfact=scale,yfact=scale,origin=point) if attempt else footprint
        try:
            places=landings(floor,point,inward,services)
        except ValueError:
            continue
        if sheet==CORE:break
        free=floor.buffer(-25)
        for pos in places:
            free=free.difference(box(pos[0]-49,pos[1]-49,pos[0]+49,pos[1]+49))
        if not free.is_empty:break
    else:raise ValueError(f'No usable interior for {name(sheet,unit)}')
    floor=orient(floor,sign=-1)
    flat,wall,ceiling=materials
    sections=['namespace="ZDoom";',f'sector {{ heightfloor=0; heightceiling={DATA["headroom"]}; texturefloor="{flat}"; textureceiling="{ceiling}"; lightlevel=180; }}']
    verts={};side=0
    for ring in [floor.exterior,*floor.interiors]:
        points=[]
        for x,y in ring.coords:
            key=(round(x),round(y))
            if key not in verts:
                verts[key]=len(verts);sections.append(f'vertex {{ x={key[0]}; y={key[1]}; }}')
            points.append(verts[key])
        for a,b in zip(points,points[1:]):
            if a==b:continue
            sections.append(f'sidedef {{ sector=0; texturemiddle="{wall}"; }}')
            sections.append(f'linedef {{ v1={a}; v2={b}; sidefront={side}; blocking=true; }}');side+=1
    door=xy_at(point,inward,DATA['portal_offset'])
    sections.append(thing(PORTAL,door,bearing(inward),(unit,1,sheet)))
    for kind,x,y,yaw,args,tid in player_starts(places,inward,0):
        sections.append(thing(kind,(x,y),yaw,args,tid))
    furniture=[]
    if sheet!=CORE:
        for kind,radius in ((30987,56),(DATA['chair_editor'],24)):
            floor_space=floor.buffer(-(radius+2))
            for x,y in places:
                floor_space=floor_space.difference(box(x-radius-23,y-radius-23,x+radius+23,y+radius+23))
            for x,y,r in furniture:
                floor_space=floor_space.difference(box(x-radius-r-6,y-radius-r-6,x+radius+r+6,y+radius+r+6))
            floor_space=floor_space.difference(Point(door).buffer(radius+80))
            if floor_space.is_empty:continue
            pt=floor_space.representative_point();xy=(round(pt.x),round(pt.y))
            furniture.append((*xy,radius));sections.append(thing(kind,xy,bearing(inward)))
        if not furniture:
            # The near-door circulation is already represented by the eight starts.
            empty=floor.buffer(-26)
            for x,y in places:empty=empty.difference(box(x-49,y-49,x+49,y+49))
            if empty.is_empty:raise ValueError(f'No furnishing space in {name(sheet,unit)}')
            pt=empty.representative_point();sections.append(thing(DATA['chair_editor'],(round(pt.x),round(pt.y)),bearing(inward)))
    room = wad(name(sheet,unit),'\n'.join(sections)+'\n')
    return append_arena(room, JUSTICE)[0]


def atlas_units(sheet, rooms, areas, materials):
    from shapely import union_all
    if sheet==3:
        # Old hub saves identify these houses by map name and return number.
        # Preserve the published slots, then number new dwellings by location.
        at_door={}
        for room,hinge in rooms:
            hx,hy,dx,dy=hinge
            point=((hx+dx)*UNITS,(hy+dy)*UNITS)
            key=xy_at(point,(dy,-dx),DATA['portal_offset'])
            if key in at_door:raise ValueError(f'Duplicate Barracas doorway at {key}')
            at_door[key]=(room,hinge)
        retained=[tuple(pos) for pos in DATA['barracas_5_18_30_door_positions']]
        rooms=[at_door.pop(pos) for pos in retained]
        rooms.extend(at_door[pos] for pos in sorted(at_door))
    flat,_,wall,stone=materials
    free=union_all([p for role,p in areas if role in ('ground','main','street','return','field','water','dive')])
    emitted=[];objects=[]
    for unit,(room,hinge) in enumerate(rooms):
        hx,hy,dx,dy=hinge
        point=((hx+dx)*UNITS,(hy+dy)*UNITS)
        outward=(dy,-dx)
        # Clip before expanding to map units; a small street neighbourhood is sufficient.
        local=free.intersection(Point(point[0]/UNITS,point[1]/UNITS).buffer(37))
        local=affinity.scale(local,xfact=UNITS,yfact=UNITS,origin=(0,0))
        ext=landings(local,point,outward)
        for kind,x,y,angle,args,tid in facade(sheet,unit,point,outward,ext):
            objects.append((kind,x/UNITS,y/UNITS,angle,args,tid))
        floor=affinity.scale(room,xfact=UNITS,yfact=UNITS,origin=(0,0))
        emitted.append((name(sheet,unit),interior(sheet,unit,floor,point,(-dy,dx),(stone,wall,stone))))
    return emitted,objects


def window_tile():
    image=Image.new('RGBA',(32,DATA['headroom']+24))
    draw=ImageDraw.Draw(image)
    y0=image.height-DATA['window_head']; y1=image.height-DATA['window_sill']
    draw.rectangle((0,y0,31,y1),fill='#503a2a')
    draw.rectangle((3,y0+3,28,y1-3),fill='#455958')
    draw.rectangle((6,y0+6,25,y1-6),fill='#657774')
    draw.line((7,y0+22,17,y0+8),fill='#87918a',width=2)
    draw.rectangle((14,y0+2,17,y1-2),fill='#644a35')
    draw.rectangle((2,(y0+y1)//2,29,(y0+y1)//2+3),fill='#644a35')
    out=io.BytesIO();image.save(out,format='PNG');return out.getvalue()


def window_lines(windows,areas,vertex,sides,lines):
    from shapely import STRtree
    if not windows:return
    polys=[p for _,p in areas];index=STRtree(polys);shared={}
    for x,y,nx,ny in windows:
        cx,cy=x-nx*.12,y-ny*.12
        hit=index.query(Point(cx,cy),predicate='intersects')
        if not len(hit):continue
        sector=int(hit[0])
        if areas[sector][0] in ('wall','rock','chamber'):continue
        # A middle texture in the exterior sector leaves the whole wall filled.
        if sector not in shared:
            shared[sector]=len(sides)
            sides.append(f'sidedef {{ sector={sector}; texturemiddle="CAUWIND"; }}')
        face=shared[sector]
        a=vertex((cx-ny*.48,cy+nx*.48));b=vertex((cx+ny*.48,cy-nx*.48))
        lines.append(f'linedef {{ v1={a}; v2={b}; sidefront={face}; sideback={face}; twosided=true; dontpegbottom=true; }}')


def core_count():
    core=json.loads((ROOT/'assets/buenos_aires/CITY.json').read_bytes())
    return sum(b['profile']=='house' for b in core['buildings'])


def declarations(homes):
    lines=[f'map {home} "$CA_BA_HOMES" {{ cluster=434 nointermission UnFreezeSinglePlayerConversations }}' for home in homes]
    lines.extend(['DoomEdNums {',f'{PORTAL} = CaelumUrbanHousePortal',f'{DATA["chair_editor"]} = CaelumRestChair','}'])
    return ('\n'.join(lines)+'\n').encode()
