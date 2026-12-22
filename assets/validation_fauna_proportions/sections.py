"""Compare physical sections and animation signatures of the five shipped meshes."""

import hashlib
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from scipy.spatial import ConvexHull
from scipy.sparse import coo_array
from scipy.sparse.csgraph import connected_components

from portraits import STATIONS
from anatomy import outer_y
from geometry import measure, mesh_for, read_model, selections


def intersect(triangles, axis, at):
    """Exact line segments where the horizontal or transverse plane slices the triangle soup."""
    previous = triangles
    following = np.roll(triangles, -1, axis=1)
    lo = previous[:, :, axis]
    hi = following[:, :, axis]
    cross = ((lo <= at) & (hi > at)) | ((hi <= at) & (lo > at))
    if not np.any(cross):
        return np.empty((0, 3))
    a = previous[cross]
    b = following[cross]
    t = (at - a[:, axis]) / (b[:, axis] - a[:, axis])
    return a + t[:, None] * (b - a)


def span(xs):
    return round(float(np.ptp(xs)), 3)


def horse(closed, faces):
    result = {}
    tri = closed[faces]
    for z in (1.2, 6.1, 12.3, 21.8):
        points = intersect(tri, 2, z)
        for side in (-1, 1):
            for fore in (True, False):
                # Distinguish the two forelegs, both hind legs and the hanging tail.
                xr = (4, 23) if fore else (-28, -7)
                p = points[
                    (side * points[:, 1] > 0)
                    & (points[:, 0] > xr[0])
                    & (points[:, 0] < xr[1])
                ]
                assert len(p) >= 3, (z, xr, side)
                key = ("front" if fore else "hind") + (
                    "_right" if side < 0 else "_left"
                )
                result.setdefault(key, {})[str(z)] = dict(
                    lateral_width=span(p[:, 1]),
                    front_back_depth=span(p[:, 0]),
                    section_area=round(ConvexHull(p[:, :2]).volume, 3),
                )
    hooves = closed[np.abs(closed[:, 2]) < 0.05]
    assert len({(p[0] > 0, p[1] > 0) for p in hooves}) == 4
    return dict(leg_sections_at_height=result, grounded_hooves=4)


def bull(closed, faces):
    triangle = closed[faces]
    xnose = closed[:, 0].max()
    result = {}
    for name, x in [
        ("loin", -12),
        ("ribs", 0),
        ("chest", 12),
        ("forehead_cheek", xnose - 10),
        ("muzzle", xnose - 4.2),
    ]:
        cut = intersect(triangle, 0, x)
        if name in ("forehead_cheek", "muzzle"):
            cut = cut[cut[:, 2] < 0.735 * closed[:, 2].max()]
        else:
            cut = cut[cut[:, 2] >= 18]
        assert len(cut) > 5, (name, x)
        result[name] = dict(
            x=round(float(x), 3),
            width=span(cut[:, 1]),
            top=round(float(cut[:, 2].max()), 3),
        )
    return result


def ears(zfile, kind):
    name = f"models/caelum/fauna/{kind}.md3"
    raw, faces = mesh_for(zfile, {0: (name, 0, (1, 1, 1), "", True)}, 1)
    p, index = np.unique(raw, axis=0, return_inverse=True)
    f = index[faces]
    a, b, c = f.T
    graph = coo_array(
        (np.ones(len(a) * 3), (np.r_[a, b, c], np.r_[b, c, a])), shape=(len(p), len(p))
    )
    rows, groups = connected_components(graph, directed=False)
    components = [(p[groups == j], p[f[groups[f[:, 0]] == j]]) for j in range(rows)]
    skulls = [
        (p, t)
        for p, t in components
        if p[:, 1].min() < -2.5
        and p[:, 1].max() > 2.5
        and p[:, 0].min() < 18
        and p[:, 0].max() > 28
        and p[:, 2].max() > 27
    ]
    assert skulls, kind
    skull, tri = max(skulls, key=lambda a: a[0][:, 2].max())
    crown = float(skull[:, 2].max())
    results = []
    for side in (-1, 1):
        # Isolate the lateral auricle(s) above each cheek. Interior and rim can use separate shells.
        candidates = [
            p
            for p, _ in components
            if (side * p[:, 1]).min() > 0
            and p[:, 0].min() > 11.5
            and p[:, 0].max() < 28
            and p[:, 2].max() > crown - 3
            and p[:, 2].min() > crown - 13
            and np.ptp(p[:, 2]) > 1.5
        ]
        assert candidates, (kind, side, crown)
        shell = max(
            candidates, key=lambda p: (round(float(p[:, 2].max()), 1), np.ptp(p[:, 2]))
        )
        z = shell[:, 2]
        upper = float(z.max())
        height = float(np.ptp(z))
        tip = shell[z >= upper - 0.08 * height]
        root = shell[z <= z.min() + height * 0.24]
        root_dist = []
        for x, y, zz in root:
            extent = outer_y(tri, x, zz)
            if np.isfinite(extent):
                root_dist.append(float(side * y - extent))
        results.append(
            dict(
                height=round(height, 3),
                highest_point_relative_to_crown=round(upper - crown, 3),
                endpoint_x_relative_to_root=round(
                    float(tip[:, 0].mean() - root[:, 0].mean()), 3
                ),
                tip_width_x=span(tip[:, 0]),
                shell_width_x=span(shell[:, 0]),
                shell_width_y=span(shell[:, 1]),
                closest_root_to_cranium_y=(
                    round(min(root_dist), 3) if root_dist else None
                ),
            )
        )
    return results


def cat(points, faces):
    tri = points[faces]
    result = {"back": {}, "tail": {}}
    for x in (-16, -9, -2, 5, 11):
        cut = intersect(tri, 0, x)
        cut = cut[cut[:, 2] > 15]
        result["back"][str(x)] = dict(
            top=round(float(cut[:, 2].max()), 3), body_width=span(cut[:, 1])
        )
    base = -23
    tip = float(points[:, 0].min())
    result["tail"]["reach_behind_x_minus_23"] = round(base - tip, 3)
    for t in (0.25, 0.5, 0.75):
        x = base + t * (tip - base)
        cut = intersect(tri, 0, x)
        result["tail"][str(t)] = dict(
            x=round(x, 3), width=span(cut[:, 1]), depth=span(cut[:, 2])
        )
    return result


def inspect(package, gallery_file):
    records = {}
    with ZipFile(package) as game, ZipFile(gallery_file) as gallery:
        for i, name, actor, mult, bindings, keys in selections(game, gallery):
            if i not in STATIONS:
                continue
            c, f = mesh_for(game, bindings["Closed"], mult)
            o, g = mesh_for(game, bindings["Open"], mult)
            gap = measure(i, c, f, o, g)
            assert gap["opening_change"] > 0, (name, gap)
            item = dict(
                class_name=actor,
                closed=keys["Closed"],
                open=keys["Open"],
                jaw_gap=gap["opening_change"],
            )
            model, idx, scale, skin, correct = next(iter(bindings["Closed"].values()))
            model_data = game.read(model)
            surfaces = read_model(model_data)
            item.update(
                md3=model,
                md3_sha256=hashlib.sha256(model_data).hexdigest(),
                frame_count=len(surfaces[0].positions),
                triangles=sum(len(s.faces) for s in surfaces),
                skin=str(Path(model).parent / skin).replace("\\", "/"),
            )
            item["skin_sha256"] = hashlib.sha256(game.read(item["skin"])).hexdigest()
            if i == 6:
                item.update(horse(c, f))
            if i == 4:
                item.update(sections=bull(c, f))
            if i in (7, 10, 11):
                item["ears"] = ears(game, Path(model).stem)
                # Check all eight shipping strides, irrespective of triangle-count changes between versions.
                positions = (
                    np.concatenate([s.positions for s in surfaces], axis=1)
                    * np.asarray(scale)
                    * mult
                )
                assert len(positions) == 24
                run = positions[12:]
                assert len({frame.tobytes() for frame in run}) == 12
                item["run_lowest_feet_z"] = [round(float(p[:, 2].min()), 3) for p in run]
                positions = positions[:12]
                starts = positions[4]
                terminal = starts[:, 0] < starts[:, 0].min() + 4
                item["walk_tail_y_excursion"] = round(
                    float(np.ptp(positions[4:, terminal, 1].mean(axis=1))), 3
                )
                item["walk_lowest_feet_z"] = [
                    round(float(p[:, 2].min()), 3) for p in positions[4:]
                ]
                feet = {}
                for fore in (True, False):
                    for sign in (-1, 1):
                        mask = (
                            ((starts[:, 0] > 1) if fore else (starts[:, 0] < -3))
                            & (sign * starts[:, 1] > 1)
                            & (starts[:, 2] < 3)
                        )
                        assert mask.any()
                        key = ("fore" if fore else "hind") + (
                            "_left" if sign > 0 else "_right"
                        )
                        feet[key] = [
                            round(float(frame[mask, 2].min()), 3)
                            for frame in positions[4:]
                        ]
                item["walk_lowest_z_by_paw"] = feet
                assert item["walk_tail_y_excursion"] > 0
                if i != 7:
                    item.update(cat(c, f))
            records[STATIONS[i]] = item
    return records
