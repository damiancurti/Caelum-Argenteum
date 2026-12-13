"""Reproduce the nonhuman world head strips and full creator banks in memory."""
from concurrent.futures import ProcessPoolExecutor
from io import BytesIO
from pathlib import Path
import sys
from unittest.mock import patch

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "assets/generators"))
import bake_player_sprites as world
import bake_creator_portraits as creator


def check(form):
    count = 0
    save = Image.Image.save

    def compare(image, path, **kwargs):
        nonlocal count
        data = BytesIO()
        save(image, data, format="PNG", **kwargs)
        if data.getvalue() != path.read_bytes():
            raise AssertionError(str(path))
        count += 1

    with patch.object(Image.Image, "save", compare):
        centers, selected, _ = world.head_poses(form)
        for group, sample in enumerate(selected):
            tree, frame = world.rig(sample)
            for layer, choice, tint, parts in world.layers(form, tree, frame):
                if layer == "h" and form < 6:
                    continue
                path = world.OUT / f"head{form}" / f"{layer}{group}_{choice}_{tint}.png"
                world.strip(path, parts, centers[sample])
        creator.bake(form)
    return count


def check_anchors():
    # A change in MD3 surface count can move the sampled head center. The
    # in-game attachment table must match the anchor used to bake each strip.
    data = (world.DATA / "CaelumPaintedPlayer.zs").read_text(encoding="utf8")
    rows = data.split("double pose[]={", 1)[1].split("};", 1)[0].splitlines()
    stored = [row.strip().rstrip(",") for row in rows if row.strip()]
    expected = []
    for form in range(14):
        centers, _, groups = world.head_poses(form)
        expected.extend(",".join(f"{v:.3f}" for v in (group, *center))
                        for group, center in zip(groups, centers))
    assert expected == stored, "Stale painted player head pose registry"
    return len(expected)


if __name__ == "__main__":
    print(f"{check_anchors()} head attachments match the baked poses", flush=True)
    with ProcessPoolExecutor(5) as pool:
        total = sum(pool.map(check, range(2, 14)))
    print(f"{total} sprite sheets and creator layers reproduced")
