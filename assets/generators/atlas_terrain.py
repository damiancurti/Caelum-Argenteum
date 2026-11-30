"""Build connected UDMF sectors from the vectors of one campaign plan, in metres."""
from collections import defaultdict
import urban_house_hubs as urban
import atlas_water
from atlas_spatial_nodes import shipped_nodes
from atlas_houses import HOUSE,TAGS,append_native,partition
import math
import struct

from shapely import get_parts, polygonize, set_precision, union_all
from shapely.geometry import LineString, Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.strtree import STRtree

from pathlib import Path
import json

FIELD_DATA=json.loads((Path(__file__).resolve().parents[2]/"assets/campaign/ATLAS_FIELD_DATA.json").read_bytes())
REVISIT={int(sheet):card for sheet,card in FIELD_DATA["optional_return_powers"].items()}
UNITS = 32
GRID = 1 / UNITS


def polygon_parts(geometry):
    if geometry.geom_type == "Polygon":
        if geometry.area > 0:
            yield geometry
    elif hasattr(geometry, "geoms"):
        for part in geometry.geoms:
            yield from polygon_parts(part)


def snapped(geometry):
    if not geometry.is_valid:
        geometry = geometry.buffer(0)
    return set_precision(geometry, GRID)


def geometry(plan,joinery=None,*,terraced_water=False,landings=None):
    width, height = plan["width"], plan["height"]
    bounds = box(-width/2, -height/2, width/2, height/2)
    layers = defaultdict(list)
    trees = []
    for role, filled, line_width, points in plan["shapes"]:
        if len(set(points)) < 2:
            continue
        if role == "tree":
            if len(points)>2:
                centre=Polygon(points).centroid
                if bounds.contains(centre):
                    trees.append((centre.x,centre.y))
            continue
        if filled:
            if len(set(points)) < 3:
                continue
            shape = Polygon(points)
            if not shape.is_valid:
                shape=shape.buffer(0)
        else:
            radius=max(line_width/2, {"main":2.3,"return":1.7,"street":2.8,"water":1.2}.get(role,.8))
            shape=LineString(points).simplify(.22).buffer(radius,quad_segs=2)
        clipped=snapped(shape.intersection(bounds))
        if not clipped.is_empty:
            layers[role].append(clipped)
    markers = [xy for _,xy in plan["markers"]]
    markers += [xy for _,xy,_ in plan.get("district_sites",[])]
    # The printed symbols cover the pavement underneath. Restore a usable
    # landing around those symbols before intersecting outlines and streets.
    from shapely.ops import nearest_points
    paths=union_all(layers["main"]+layers["return"]+layers["street"],grid_size=GRID)
    for xy in markers:
        point=Point(xy)
        layers["main"].append(point.buffer(8.5,quad_segs=3))
        if not paths.is_empty and point.distance(paths)>0:
            doorstep,pavement=nearest_points(point,paths)
            layers["main"].append(LineString([doorstep,pavement]).buffer(4.2,quad_segs=3))
    # The urban crossings are whole streets on one map. Keep both lanes
    # continuous to either side, including space around the wayfinding posts.
    if plan["sheet"] in (4,15):
        for label,(x,y) in dict(plan["markers"]).items():
            if label not in ("A","B","C","D"):continue
            ends=[(x-19,y),(x+19,y)] if label in ("A","C") else [(x,y-19),(x,y+19)]
            layers["main"].append(LineString(ends).buffer(5.5,cap_style="square"))
    combined={kind:snapped(union_all(parts,grid_size=GRID)) for kind,parts in layers.items()}
    buildings=combined.get("building",Polygon())
    routes=union_all([combined.get(k,Polygon()) for k in ("main","return","street")],grid_size=GRID)
    buildings=snapped(buildings.difference(routes))
    # A moving crossing lies across a secondary trail, leaving the main road
    # usable. Keep the sector tag local to the corresponding district puzzle.
    from shapely.ops import nearest_points
    paths=[LineString(points) for role,_,_,points in plan["shapes"] if role=="return" and len(points)>1]
    if not paths:
        paths=[LineString(points) for role,_,_,points in plan["shapes"] if role=="street" and len(points)>1]
    passages=[]
    if 4<=plan["sheet"]<=77:
        primary=dict(plan["markers"])
        passages.append((9370,primary.get("P",primary["3"])))
        if plan["sheet"] in REVISIT:passages.append((9378,primary["b"]))
        for i,district in enumerate(plan.get("districts",[])):
            passages.append((9371+i,dict(district["markers"])["P"]))
    gates=[]
    for tag,coord in passages:
        if not paths:continue
        pos=Point(coord)
        path=min(paths,key=pos.distance)
        along=path.project(pos)
        surface=Polygon()
        for offset in (10,-10,24,-24,48,-48,96,-96):
            station=max(0,min(path.length,along+offset))
            centre=path.interpolate(station)
            prev=path.interpolate(max(0,station-1));nxt=path.interpolate(min(path.length,station+1))
            dx=nxt.x-prev.x;dy=nxt.y-prev.y;length=math.hypot(dx,dy)
            if length==0:continue
            dx,dy=dx/length,dy/length
            cross=LineString([(centre.x-dy*10,centre.y+dx*10),(centre.x+dy*10,centre.y-dx*10)])
            surface=snapped(cross.buffer(.40,cap_style="flat").intersection(bounds))
            for location in markers:surface=surface.difference(Point(location).buffer(8.5,quad_segs=3))
            main=combined.get("main",Polygon())
            surface=snapped(surface.difference(main))
            if surface.area>=1:break
        if surface.area<1:continue
        key=f"gate{tag}"
        combined[key]=surface
        gates.append(key)
    # The lunar audience is beyond a closed chamber wall. Its review build
    # leaves the foyer, two galleries and balcony available at any reputation.
    if plan["sheet"]==80:
        centre=Point(dict(plan["markers"])["E"])
        enclosure=centre.buffer(12,quad_segs=4).boundary.buffer(.45,join_style="mitre")
        combined["chamber"]=snapped(enclosure)
    dive=FIELD_DATA["dive_landmarks"].get(str(plan["sheet"]))
    if dive:
        # Flood the marked landing. Adjacent passageways and the bell remain breathable.
        combined["dive"]=snapped(Point(dict(plan["markers"])[dive]).buffer(8.5,quad_segs=3))
    from shapely.prepared import prep
    raised=combined.get("rock",Polygon()).difference(routes)
    barriers=union_all([combined[k] for k in ["chamber",*gates] if k in combined])
    excluded=union_all([buildings,raised,barriers])
    outdoors=prep(bounds.difference(excluded))
    hard_out=prep(bounds.difference(union_all([buildings,barriers])))
    aprons=[]
    parts=defaultdict(list)
    mouths=[]
    has_district=urban.has_additional_district(plan["sheet"])
    if has_district:
        def outline_union(outlines):
            return union_all([snapped(Polygon(points)) for points in outlines if len(set(points))>=3],grid_size=GRID)
        protected=outline_union(plan["other_buildings"])
        housing=snapped(outline_union(plan["house_roofs"]).difference(protected))
        roof_cover=prep(housing.buffer(GRID))
    def parcels():
        for block in polygon_parts(buildings):
            if urban.was_numbered(plan,block):
                yield block,True,False
            elif not has_district or not urban.additional_district(plan,block) or not housing.intersects(block):
                yield block,False,False
            elif roof_cover.covers(block):
                yield block,False,True
            else:
                # A house may abut a dock, workshop or puzzle building. Give the
                # original non-domestic footprint priority over shared area.
                for part in polygon_parts(snapped(block.difference(housing))):yield part,False,False
                for part in polygon_parts(snapped(block.intersection(housing))):yield part,False,True
    recovered_units=[]
    additional_units=[]
    published_units=[] if joinery is None else joinery.setdefault("units",[])
    for block,published,extra in parcels():
        units=published_units if published else additional_units if extra else None
        recovered=recovered_units if published else additional_units
        pieces,hinges,windows=partition(block,routes,outdoors,barriers,hard_out,aprons,units,recovered=recovered)
        if (published or extra) and joinery is not None:joinery.setdefault("facade_windows",[]).extend(windows)
        for kind,part in pieces.items():parts[kind].append(part)
        for hx,hy,dx,dy in hinges:
            x=hx+dx;y=hy+dy
            mouths.append(Polygon([(x+dx*t-dy*s,y+dy*t+dx*s) for t,s in ((-1.05,-2),(1.05,-2),(1.05,.60),(-1.05,.60))]))
        if joinery is not None and hinges:
            joinery["doors"].extend(hinges)
            joinery["windows"].extend(windows)
    if joinery is not None:
        published_units.extend(recovered_units)
        published_units.extend(additional_units)
    if aprons:combined["street"]=snapped(union_all([combined.get("street",Polygon()),*aprons]))
    for kind,parts_for_kind in parts.items():
        combined[kind]=snapped(union_all(parts_for_kind,grid_size=GRID))
    combined.pop("building",None)
    order=["chamber",*gates,"dive","main","return","street","wall","room","doorway","window","water","rock","field"]
    # Disjoint regions first. Noding their boundaries together ensures that
    # rooms, doors and long curved streets share identical edge endpoints.
    visible=[]
    covered=Polygon()
    for role in order:
        area=combined.get(role)
        if area is None or area.is_empty:continue
        area=snapped(area.difference(covered).intersection(bounds))
        if role=="water" and terraced_water and plan["sheet"] not in FIELD_DATA["submerged_destinations"]:
            for depth,band in atlas_water.shore_bands(area,UNITS,GRID,landings):
                visible.extend((f"shore{depth}",p) for p in polygon_parts(band))
        else:
            visible.extend((role,p) for p in polygon_parts(area))
        covered=snapped(covered.union(area))
    visible.extend(("ground",p) for p in polygon_parts(snapped(bounds.difference(covered))))
    roles=[kind for kind,_ in visible];polys=[p for _,p in visible]
    index=STRtree(polys)
    borders=union_all([p.boundary for p in polys],grid_size=GRID)
    sectors=[]
    mouth_zone=prep(union_all(mouths).buffer(.035)) if mouths else None
    doorway_edges=prep(combined.get("doorway",Polygon()).buffer(.04))
    for face in get_parts(polygonize(list(get_parts(borders)))):
        if face.area<=0:continue
        sample=face.representative_point()
        hits=index.query(sample,predicate="intersects")
        # Snapping adjoining overlaps can leave slivers thinner than one map
        # unit but hundreds of metres long. They still need a two-sided sector.
        owner=int(hits[0]) if len(hits) else int(index.nearest(sample))
        role=roles[owner]
        # Grid noding can leave a sub-unit wall along an otherwise clear
        # threshold. Such a sliver would still block native player collision.
        if role=="wall" and mouth_zone is not None and mouth_zone.intersects(face) and face.buffer(-.04).is_empty and doorway_edges.intersects(face):
            role="ground"
        sectors.append((role,orient(face,sign=-1)))
    sectors.sort(key=lambda pair:(pair[1].bounds,pair[0],pair[1].area))
    walk=combined.get("main",Polygon()).union(combined.get("return",Polygon()))
    clearance=walk.buffer(1)
    return sectors,[p for p in trees if not clearance.contains(Point(p))]


def wad(name, text):
    payload_text = text.encode("utf8")
    entries = [(name, b""), ("TEXTMAP", payload_text)]
    nodes = shipped_nodes(name, payload_text)
    if nodes is not None:
        entries.append(("ZNODES", nodes))
    entries.append(("ENDMAP", b""))
    offset=12;payload=[];directory=[]
    for label,blob in entries:
        directory.append(struct.pack("<ii8s",offset,len(blob),label.encode()))
        payload.append(blob);offset+=len(blob)
    return struct.pack("<4sii",b"PWAD",len(entries),offset)+b"".join(payload+directory)


def compile_map(name, plan, materials, things, foliage, interiors=None):
    joinery={"doors":[],"windows":[]}
    ordinary=plan["sheet"] not in FIELD_DATA["submerged_destinations"] and any(shape[0]=="water" for shape in plan["shapes"])
    sheet=plan["sheet"]
    has_houses=urban.has_additional_district(sheet) or sheet in urban.DATA["urban_sheets"] or str(sheet) in urban.DATA["residential_landmarks"]
    preserve_entries=ordinary and has_houses
    areas, trees=geometry(plan,joinery,terraced_water=ordinary and not preserve_entries)
    things=list(things)
    landings=None
    if joinery.get("units"):
        if interiors is None:raise ValueError("An interior map output is required for urban houses")
        homes,entrances=urban.atlas_units(plan["sheet"],joinery["units"],areas,materials)
        interiors.extend(homes)
        things.extend(entrances)
        if preserve_entries:
            landings=atlas_water.entrance_aprons(entrances,len(urban.PLAYERS),urban.DATA["edge_clearance"],UNITS)
    if preserve_entries:
        areas,trees=geometry(plan,terraced_water=True,landings=landings)
    submerged=plan["sheet"] in FIELD_DATA["submerged_destinations"]
    land,road,wall,stone=materials
    indoor=plan["sheet"] in (37,38,40,51,52,65,66,67,68,69,70,71,72,80)
    if plan["sheet"] in (3,4):
        land="CXPASOLI";road="CXADOQUI"
    roof="CXCHAFAB" if plan["sheet"] in (3,4,5,6) else stone
    surface={
        "ground":(0,land),"main":(0,road),"return":(0,stone),"street":(0,road),
        "field":(4,land),"rock":(96,stone),"water":(-16,"CVPL06"),
        "room":(0,stone),"doorway":(0,stone),"window":(HOUSE["window_sill"],"CMWD01"),"wall":(HOUSE["height"],roof),"dive":(0,road),
    }
    surface.update({f"shore{depth}":(-depth,atlas_water.DATA["bed_flat"]) for depth in atlas_water.DATA["bed_depths_mu"]})
    vertices={};edges={};side=[];sectors=[];lines=[]
    def vertex(p):
        key=(round(p[0]*UNITS),round(p[1]*UNITS))
        if key not in vertices:vertices[key]=len(vertices)
        return vertices[key]
    hinges=[Point(x+dx-dy*.21,y+dy+dx*.21) for x,y,dx,dy in joinery["doors"]]
    door_index=STRtree(hinges)
    door_sectors={}
    for role,polygon in areas:
        gate=role.startswith("gate")
        shore=role.startswith("shore")
        floor,flat=(96,wall) if gate else (512,stone) if role=="chamber" else surface[role]
        ceiling=512 if indoor else 2048
        upper=stone if indoor else "F_SKY1"
        sector=len(sectors)
        wet=submerged and role in ("dive","water")
        tag=f"id={role[4:]}; " if gate else f"id={TAGS[role]}; " if role in TAGS else "id=237; " if wet else ""
        if shore:tag=f'id={atlas_water.DATA["host_tag"]}; '
        if role=="doorway" and hinges:
            door_sectors[sector]=int(door_index.nearest(polygon.representative_point()))
            tag=f"id={13000+door_sectors[sector]}; "
        sectors.append(f'sector {{ {tag}heightfloor={floor}; heightceiling={ceiling}; texturefloor="{flat}"; textureceiling="{upper}"; lightlevel={160 if role=="room" or indoor else 208}; }}')
        for ring in [polygon.exterior,*polygon.interiors]:
            ids=[vertex(p) for p in ring.coords]
            for a,b in zip(ids,ids[1:]):
                if a==b:continue
                key=(min(a,b),max(a,b))
                rec=edges.setdefault(key,[])
                rec.append((a,b,sector,role))
    positions=list(vertices)
    for rec in edges.values():
        if len(rec)>2:raise ValueError(f"Nonmanifold edge in {name}: {rec}")
        a,b,sector,role=rec[0]; front=len(side)
        if len(rec)==1:
            x1,y1=positions[a];x2,y2=positions[b]
            border=(x1==x2 and abs(x1)==plan["width"]*UNITS/2) or (y1==y2 and abs(y1)==plan["height"]*UNITS/2)
            if not border:raise ValueError(f"Unpaired internal edge in {name}: {positions[a]} {positions[b]}")
            side.append(f'sidedef {{ sector={sector}; texturemiddle="{wall}"; }}')
            prop="blocking=true;" if indoor else "blocking=true; special=9;"
        else:
            aa,bb,other,opposite=rec[1]
            if (aa,bb)!=(b,a):raise ValueError(f"Bad winding in {name}")
            side.append(f'sidedef {{ sector={sector}; texturetop="{wall}"; texturebottom="{wall}"; }}')
            side.append(f'sidedef {{ sector={other}; texturetop="{wall}"; texturebottom="{wall}"; }}')
            prop=f"sideback={front+1}; twosided=true;"
            if (sector in door_sectors) != (other in door_sectors):
                identity=door_sectors[sector] if sector in door_sectors else door_sectors[other]
                prop+=f" special=249; arg0={12000+identity}; arg1=32; arg2=32; playeruse=true; playeruseback=true; repeatspecial=true;"
        lines.append(f"linedef {{ v1={a}; v2={b}; sidefront={front}; {prop} }}")
    if submerged and any("id=237;" in sector for sector in sectors):
        # Native nonsolid water uses the campaign trial's 160/2 floor special.
        # Its top follows the existing 144-unit room ceiling; swimmers can surface
        # in the taller passage. This does not alter the floor or threshold heights.
        control=len(sectors)
        sectors.append('sector { heightfloor=-16; heightceiling=144; texturefloor="CAPOOL01"; textureceiling="CAPOOL01"; lightlevel=160; }')
        x=plan["width"]/2+2
        corners=[(x,0),(x,1),(x+1,1),(x+1,0)]
        for i,(a,b) in enumerate(zip(corners,corners[1:]+corners[:1])):
            front=len(side)
            side.append(f'sidedef {{ sector={control}; texturemiddle="CAPOOL01"; }}')
            side.append('sidedef { sector=0; texturemiddle="-"; }')
            special="special=160; arg0=237; arg1=2; arg3=128;" if i==0 else ""
            lines.append(f'linedef {{ v1={vertex(a)}; v2={vertex(b)}; sidefront={front}; sideback={front+1}; twosided=true; blocking=true; {special} }}')
    if any(role.startswith("shore") for role,_ in areas):
        atlas_water.add_control(plan,sectors,side,lines,vertex)
    urban.window_lines(joinery.get("facade_windows",[]),areas,vertex,side,lines)
    append_native({role for role,_ in areas},joinery["doors"],plan,roof,wall,lines,side,sectors,vertex)
    if foliage:
        things=things+[(foliage,x,y,0,(),0) for x,y in trees]
    objects=[]
    for typ,x,y,angle,args,tid in things:
        flags=" ".join(f"arg{i}={int(val)};" for i,val in enumerate(args))
        objects.append(f"thing {{ type={typ}; x={round(x*UNITS)}; y={round(y*UNITS)}; angle={angle}; id={tid}; {flags} skill1=true; skill2=true; skill3=true; skill4=true; skill5=true; single=true; coop=true; dm=true; }}")
    text='\n'.join(['namespace="ZDoom";',*(f"vertex {{ x={x}; y={y}; }}" for x,y in vertices),
                    *lines,*side,*sectors,*objects,''])
    stats=dict(sectors=len(sectors),lines=len(lines),vertices=len(vertices),things=len(objects),doors=len(joinery["doors"]),windows=len(joinery["windows"]))
    if joinery.get("units"):stats.update(urban_hubs=len(joinery["units"]),facade_windows=len(joinery["facade_windows"]))
    return wad(name,text),stats
