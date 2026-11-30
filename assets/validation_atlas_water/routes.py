"""Locate a two-bank traversal on the compiled UDMF for a real player-sized body."""
from math import ceil
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"build/atlas-lib"), str(ROOT/"assets/validation_v5_18_29")]
from check_urban_geometry import collision
from check_urban_houses import blocks
from shapely import get_parts, union_all
from shapely.geometry import LineString, Point, box


def crossing(source):
    surfaces, shapes, _ = collision(source)
    data = list(blocks(source, "sector"))
    wet = union_all([p for p, s in zip(shapes, data) if s.get("id") == "238"])
    bottom = union_all([p for p, s in zip(shapes, data) if s.get("id") == "238" and s["heightfloor"] == "-96"]).buffer(-26)
    dry = union_all([p for (z, _), p, s in zip(surfaces, shapes, data)
                     if 0 <= z <= 4 and s.get("id", "0") == "0"])
    obstructions = union_all([Point(float(t["x"]),float(t["y"])).buffer(45)
                             for t in blocks(source, "thing")])
    xmin, ymin, xmax, ymax = wet.bounds
    candidates = []
    coasts = []
    for y in range(ceil(ymin/64)*64, int(ymax), 64):
        for line in get_parts(wet.intersection(LineString([(xmin-12,y),(xmax+12,y)]))):
            if line.geom_type != "LineString" or line.length <= 455:
                continue
            ax, _, bx, _ = line.bounds
            for heading,shore in ((1,ax),(-1,bx)):
                start=round(shore-heading*96)
                mid=round(shore+heading*350)
                rear=sorted((shore-heading*145,shore-heading*30))
                reach=sorted((start,mid))
                if (dry.covers(box(rear[0],y-24,rear[1],y+24))
                    and bottom.covers(box(mid-35,y-24,mid+35,y+24))
                    and not obstructions.intersects(box(reach[0],y-18,reach[1],y+18))):
                    coasts.append((start,y,mid))
            if line.length>2200:
                continue
            if not dry.covers(box(ax-150,y-24,ax-32,y+24)) or not dry.covers(box(bx+32,y-24,bx+150,y+24)):
                continue
            if obstructions.intersects(box(ax-110,y-18,bx+100,y+18)):
                continue
            centre = max(get_parts(bottom.intersection(line)), key=lambda p:p.length, default=None)
            if centre is None or centre.length < 75:
                continue
            mid = centre.interpolate(.5, normalized=True).x
            candidates.append((abs(line.length-680),round(ax)-96,y,round(mid),round(bx)+78))
    if not candidates:
        if not coasts:raise ValueError("No unobstructed shore lane")
        start,y,mid=min(coasts)
        return {"start":start,"y":y,"mid":mid,"finish":start,"return":True}
    _,start,y,mid,finish = min(candidates)
    return {"start":start,"y":y,"mid":mid,"finish":finish}
