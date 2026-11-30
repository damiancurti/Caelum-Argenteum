"""Build map-local habitat placements from the authored floor plan and route geometry."""
import json
import math
import random
from pathlib import Path

from shapely import union_all
from shapely.geometry import LineString, Point
from shapely.prepared import prep

from atlas_terrain import geometry
from campaign_atlas import ROOT, destinations
from generate_atlas_layouts import features, lump
from read_campaign_plans import read

DATA = json.loads((ROOT / "assets/campaign/ATLAS_HABITATS.json").read_bytes())


class Habitat:
    def __init__(self, plan, row, catalogue):
        areas, trees = geometry(plan)
        objects = features(plan, row, catalogue)[0]
        # Only bare, walkable land is eligible. Corridors, roofs, puzzle markers,
        # starts, water, rock and original trees keep their authored clearance.
        soil = union_all([shape for role, shape in areas if role in ("ground", "field")])
        occupied = [Point(x, y).buffer(4) for x, y in trees]
        occupied.extend(Point(x, y).buffer(7) for _, x, y, *_ in objects)
        self.free = prep(soil.difference(union_all(occupied)).buffer(-DATA["planting"]["tree_clearance_metres"]))
        self.routes = [LineString(points) for role, filled, _, points in plan["shapes"]
                       if role in ("main", "return", "street") and not filled and len(set(points)) > 1]
        self.weights = [route.length for route in self.routes]

    def sample(self, rng, offsets):
        line = rng.choices(self.routes, self.weights)[0]
        distance = rng.random() * line.length
        point = line.interpolate(distance)
        a = line.interpolate(max(0, distance - 1))
        b = line.interpolate(min(line.length, distance + 1))
        angle = math.atan2(b.y - a.y, b.x - a.x) + rng.choice((-1, 1)) * math.pi / 2
        offset = rng.uniform(*offsets)
        return Point(round(point.x + math.cos(angle) * offset), round(point.y + math.sin(angle) * offset))


def vegetation(habitat, row):
    n, region = row["numero"], row["region_id"]
    rng = random.Random(94200 + n)
    recipe = DATA["planting"]
    palette = DATA["palettes"][region]
    trees = [name for name in palette if not name.startswith(":")]
    herbs = [name[1:] for name in palette if name.startswith(":")]
    result, centres = [], []
    def add(actor, point):
        result.append([actor, int(point.x * DATA["units_per_metre"]), int(point.y * DATA["units_per_metre"]), rng.randrange(360)])
    for _ in range(recipe["stations"] * 18):
        if len(centres) == recipe["stations"] or not habitat.routes:
            break
        p = habitat.sample(rng, recipe["road_offset_metres"])
        if not habitat.free.contains(p) or any(p.distance(q) < recipe["group_separation_metres"] for q in centres):
            continue
        tree = trees[len(centres) % len(trees)]
        add("CaelumTree" + tree + ("Adult" if len(centres) % 3 == 0 else "Young"), p)
        centres.append(p)
        for side in range(recipe["understory_per_station"] if herbs else 0):
            angle = rng.uniform(0, math.tau) + side * math.pi
            q = Point(round(p.x + 4 * math.cos(angle)), round(p.y + 4 * math.sin(angle)))
            if habitat.free.contains(q) and all(math.hypot(q.x - x / 32, q.y - y / 32) >= 2 for _, x, y, _ in result):
                add("CaelumSource" + rng.choice(herbs), q)
    return result


def write_placements(output, classname, locations):
    types = sorted({item[0] for spots in locations.values() for item in spots})
    lines = ["// Generado desde los planos regionales del atlas.", f"class {classname} : Object play", "{",
             "    static Class<Actor> Species(int index)", "    {", "        switch(index)", "        {"]
    for i, actor in enumerate(types):
        lines.append(f'        case {i}: return "{actor}";')
    lines += ["        }", "        return null;", "    }",
              "    static void Place(int kind,int x,int y,int angle)", "    {",
              "        vector2 point=(x,y);", "        let surface=level.PointInSector(point);",
              "        if(surface==null)return;", "        double z=surface.floorplane.ZatPoint(point);",
              "        let placed=Actor.Spawn(Species(kind),(x,y,z),NO_REPLACE);",
              "        if(placed!=null)placed.Angle=angle;", "    }"]
    # GZDoom 4.14.2 has a limited VM register space per function. Keep the
    # placement loops in separate functions for large destination catalogues.
    for n, spots in locations.items():
        lines += [f"    static void Sheet{n}()", "    {", "        static const int spots[] = {"]
        lines += [f"            {types.index(actor)},{x},{y},{angle}" + ("," if i+1<len(spots) else "") for i,(actor,x,y,angle) in enumerate(spots)]
        lines += ["        };","        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);","    }"]
    lines += ["    static void Install(int sheet)","    {","        switch(sheet)","        {"]
    lines += [f"        case {n}: Sheet{n}(); break;" for n in locations]
    output.write_bytes(("\n".join(lines+["        }","    }","}",""])).encode())


def inputs():
    plans = read(ROOT)
    catalog = json.loads((ROOT / "assets/bestiary/CATALOGUE.json").read_bytes())
    return plans, {i: a.get("actor_class") for i, a in enumerate(catalog["entries"], 1)}


def main():
    plans, catalogue = inputs()
    locations = {}
    for row in destinations()[2:]:
        n = row["numero"]
        if row["region_id"] in DATA["palettes"] and n not in DATA["excluded_sheets"]:
            stations = vegetation(Habitat(plans[n], row, catalogue), row)
            if stations:
                locations[n] = stations
    write_placements(ROOT / "src/caelum/data/CaelumAtlasPlantings.zs", "CaelumAtlasPlantings", locations)
    print(sum(map(len, locations.values())), "plants across", len(locations), "maps")


if __name__ == "__main__":
    main()
