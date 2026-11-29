"""Build the atlas shoreline inside the original visible water footprint."""
import json
from pathlib import Path

from shapely import set_precision, union_all
from shapely.geometry import MultiPoint


DATA = json.loads((Path(__file__).resolve().parents[2] / "assets/campaign/ATLAS_WATER.json").read_bytes())


def entrance_aprons(entrances, player_count, clearance, units):
    """Preserve the old wading floor between a house door and its existing return starts."""
    sectors = []
    group_size = 1 + player_count
    for offset in range(0, len(entrances), group_size):
        group = entrances[offset:offset+group_size]
        positions = [(x,y) for _,x,y,*_ in group]
        sectors.append(MultiPoint(positions).convex_hull.buffer(clearance/units))
    return union_all(sectors)


def shore_bands(surface, units, grid, landings=None):
    """Yield nested shore treads; narrow branches naturally remain fordable."""
    previous = surface
    depths = DATA["bed_depths_mu"]
    for index, depth in enumerate(depths[:-1], 1):
        distance = index * DATA["shore_tread_mu"] / units
        inner = set_precision(surface.buffer(-distance, quad_segs=2), grid)
        if landings is not None and not landings.is_empty:
            inner = set_precision(inner.difference(landings.buffer(distance, quad_segs=2)), grid)
        # The original footprint is already clipped to streets, gates and houses.
        # Snapping an offset at an acute bend must not add water outside its parent.
        inner = set_precision(previous.intersection(inner), grid)
        yield depth, set_precision(previous.difference(inner), grid)
        if inner.is_empty:
            return
        previous = inner
    yield depths[-1], previous


def add_control(plan, sectors, sides, lines, vertex):
    owner = len(sectors)
    salt = 'user_ca_water_quality=2; ' if str(plan["sheet"]) in DATA["marine_sheets"] else ""
    texture = DATA["water_flat"]
    sectors.append(f'sector {{ {salt}heightfloor={-DATA["bed_depths_mu"][-1]}; heightceiling={DATA["surface_z_mu"]}; texturefloor="{texture}"; textureceiling="{texture}"; lightlevel=208; }}')
    x = plan["width"] / 2 + 2
    points = [(x, 0), (x, 1), (x + 1, 1), (x + 1, 0)]
    for index, (a, b) in enumerate(zip(points, points[1:] + points[:1])):
        front = len(sides)
        sides.append(f'sidedef {{ sector={owner}; texturemiddle="{texture}"; }}')
        sides.append('sidedef { sector=0; texturemiddle="-"; }')
        action = f'special=160; arg0={DATA["host_tag"]}; arg1=2; arg3=128;' if index == 0 else ""
        lines.append(f'linedef {{ v1={vertex(a)}; v2={vertex(b)}; sidefront={front}; sideback={front+1}; twosided=true; blocking=true; {action} }}')
