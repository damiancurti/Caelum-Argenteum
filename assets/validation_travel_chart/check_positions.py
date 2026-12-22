"""Check the live pin geometry against the chart's own outlines and regional data."""
from itertools import combinations
from pathlib import Path
import math
import sys

from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "generators"))
from generate_travel_chart import AMBA, COASTS, POINTS, ROWS, distance, geo, links, locator, pin


def check():
    outline = unary_union([Polygon([geo(x, y) for x, y in ring]).buffer(0) for ring in COASTS["ARG"]])
    detail = box(*AMBA["frame"])
    left, top, right, bottom = AMBA["frame"]
    shore = AMBA["shore"]
    water = Polygon([*shore, (right, shore[-1][1]), (right, shore[0][1])])
    channel = LineString(AMBA["riachuelo"])
    sites = {p["sheet"]: Point(pin(p)) for p in POINTS}
    assert len(set(sites.values())) == len(POINTS)
    local = []
    for point, row in zip(POINTS, ROWS):
        n = point["sheet"]
        marker = sites[n]
        if row["region_id"] == "BA":
            assert point["inset"] == "amba"
            assert detail.buffer(-10).contains(marker) and marker.y > top + AMBA["header_height"] + 10
            assert water.distance(marker) > 10 and channel.distance(marker) > 10, n
            south, west = point["south_west"]
            assert Point(locator()).distance(Point(geo(-west, -south))) < AMBA["locator_radius"]
            local.append(point)
        else:
            assert not detail.contains(marker)
            # The islands and polar plates use their own frames. Sheet 63 is at sea.
            if point["south_west"] and row["region_id"] not in ("MA", "GL") and n != 63:
                assert outline.contains(marker), (n, point["label"])
    for a, b in combinations(local, 2):
        measured = sites[a["sheet"]].distance(sites[b["sheet"]])
        expected = distance(a["south_west"], b["south_west"]) * AMBA["pixels_per_degree"] / math.radians(6371)
        # Each end can have up to half a pixel of rounding on each axis.
        assert abs(measured - expected) < math.sqrt(2)
        assert measured > 36
    bridge = LineString([pin(p) for p in local if p.get("crossing")])
    assert bridge.crosses(channel)
    for a, b, _ in links():
        if detail.contains(sites[a]) or detail.contains(sites[b]):
            continue
        path = LineString([sites[a], sites[b]])
        if path.intersects(detail):
            # Cross-plate connections follow the margin used by CaelumChartMenu.
            x, y = sites[a].coords[0]
            u, v = sites[b].coords[0]
            assert left <= min(x,u) <= max(x,u) <= right and min(y,v) < top and max(y,v) > bottom
            near, far = (top, bottom) if y < v else (bottom, top)
            bypass = LineString([(x,y), (AMBA["margin_lane"],near), (AMBA["margin_lane"],far), (u,v)])
            assert not bypass.intersects(detail)
    print(f"{len(sites)} unique pins, {len(local)} projected AMBA sites, mainland and route bounds verified")


if __name__ == "__main__":
    check()
