"""Measure the viewport margins of the robe, small magic gloves and shoes with the production ground camera at both zoom levels."""

import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageChops
from native import HERE, prepare, probe, run, image_stamp
from tiers import BASE

OBSERVER = """version "4.14.2"
class ArmourFramingProbe : StaticEventHandler {
    int id; bool blank,ready;
    override void NetworkProcess(ConsoleEvent e){if(e.Name=='observe_margin'){id=e.Args[0];blank=e.Args[1];ready=false;}}
    override void WorldTick(){
        let room=FittingRoom(StaticEventHandler.Find('FittingRoom'));
        ready=id>0 && room && room.groundItem && room.onFloor && room.groundItem.PreviewItemType()==0 && room.groundItem.WorldFinishTier()==2;
        if(ready && blank)room.groundItem.bInvisible=true;
    }
    override void RenderOverlay(RenderEvent e){
        if(!ready || !e.Camera)return;
        int stamp=2*id+int(blank);
        Screen.Dim(0xFF00FF,1,0,0,8,12);
        for(int i=0;i<15;i++)Screen.Dim((stamp & (1<<i))?0xFFFFFF:0,1,8+i*8,0,8,12);
        if(level.time%9==0)Console.Printf("ARMOUR_CAMERA_EYE %d %.3f",id,e.ViewPos.Z-e.Camera.Pos.Z);
    }
}"""


def check(game, fixture, out):
    prepare(game, out, fixture)
    p = out / "probe.pk3"
    probe(p, "ArmourFramingProbe", OBSERVER)
    cmd = []
    for slot in (3, 4, 5):
        for zoom in (0, 1):
            id = slot * 2 + zoom
            for blank in (0, 1):
                row = [
                    f"netevent outfit_select 0 {BASE[slot,0]} 2",
                    "wait 4",
                    "netevent outfit_floor 1",
                    "wait 4",
                    f"netevent outfit_detail {zoom}",
                    f"netevent observe_margin {id} {blank}",
                    "wait 18",
                    f"screenshot case{id}-{blank}.png",
                    "wait 4",
                ]
                if not cmd:
                    row = [
                        "netevent outfit_hud 0",
                        "netevent outfit_still",
                        "wait 6",
                    ] + row
                cmd.append(row)
    log = run(game, out, fixture, [p], cmd)
    # The interpolated camera travels briefly when a new model is selected. Its settled offset is checked at each zoom.
    samples = {}
    for line in log.splitlines():
        if line.startswith("ARMOUR_CAMERA_EYE "):
            _, code, value = line.split()
            samples.setdefault(int(code), []).append(float(value))
    assert set(samples) == set(range(6, 12))
    heights = {float(np.median(v)) for v in samples.values()}
    assert heights == {8.0} and all(
        v.count(8.0) > len(v) / 2 for v in samples.values()
    ), samples
    bounds = {}
    for slot in (3, 4, 5):
        for zoom in (0, 1):
            id = slot * 2 + zoom
            files = [out / f"case{id}-{n}.png" for n in (0, 1)]
            for n, source in enumerate(files):
                assert image_stamp(source) == 2 * id + n
            with Image.open(files[0]) as a, Image.open(files[1]) as b:
                d = (
                    np.asarray(
                        ImageChops.difference(a.convert("RGB"), b.convert("RGB"))
                    ).max(axis=2)
                    > 12
                )
            d[:25] = False
            y, x = np.where(d)
            assert x.size > 300
            rect = list(map(int, (x.min(), y.min(), x.max() + 1, y.max() + 1)))
            assert (
                25 < rect[0] < rect[2] < d.shape[1] - 25
                and 25 < rect[1] < rect[3] < d.shape[0] - 25
            ), (slot, zoom, rect)
            bounds[f"{slot}/{zoom}"] = rect
    record = dict(
        native_viewpoint_above_actor=sorted(heights),
        image_size=[d.shape[1], d.shape[0]],
        bounds_xyxy=bounds,
    )
    (out / "framing.json").write_text(
        json.dumps(record, indent=2) + "\n", encoding="utf8"
    )
    print(bounds)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("game", "fixture", "out"):
        p.add_argument(arg, type=Path)
    a = p.parse_args()
    check(a.game.resolve(), a.fixture.resolve(), a.out.resolve())
