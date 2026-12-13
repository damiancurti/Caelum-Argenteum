"""Render the creation menu from the same dressed meshes as the player."""
from concurrent.futures import ProcessPoolExecutor
import math
from PIL import Image
from bake_player_sprites import SRC, head_poses, layers, part, render

OUT = SRC / "graphics/caelum/creator"
SIZE = 384


def views(folder, name, parts, anchor, density, origin, crop=False):
    for rotation in range(8):
        image, (x, y), actual = render(parts, -rotation * math.pi / 4, density=density,
                                       anchor=anchor, ceiling=1200)
        assert actual == density
        left, top = SIZE // 2 - x, origin - y
        rect = image.getbbox()
        if rect and not crop:
            assert min(left+rect[0], top+rect[1], SIZE-left-rect[2], SIZE-top-rect[3]) >= 0, (name,rect,left,top)
        frame = Image.new("RGBA", (SIZE, SIZE))
        frame.paste(image, (left, top))
        frame.save(folder / f"{name}_{rotation}.png", compress_level=5)


def bake(identity):
    folder = OUT / str(identity)
    folder.mkdir(exist_ok=True, parents=True)
    centers, _, groups = head_poses(identity)
    # Idle and walking all use orientation zero, with per-frame neck motion.
    assert not any(groups[:4])
    base = f"b{identity}"
    # Test against the collar before compositing the independent head layers.
    collar = part("players", base+"_shirt", "@occlude", 0)
    for layer, style, tone, parts in layers(identity, "players", 0):
        views(folder, f"{layer}{style}_{tone}", [collar, *parts], centers[0], 6, SIZE//2)
    for pose in range(4):
        body = [part("players", base+"_"+piece, base, pose)
                for piece in ("shirt", "trousers", "belt", "boots")]
        if pose == 0:
            views(folder, "shoulders", body, centers[0], 6, SIZE//2, crop=True)
        for tone in range(4):
            skin = 6+(identity-6)//2*3+tone if identity>=6 else 3+tone if identity in (2,3) else tone
            hands = part("players", base+"_gloves", base, pose) if tone==3 else part(
                "players", base+"_hands", f"hskin{skin}", pose)
            views(folder, f"b{pose}_{tone}", [*body, hands], (0., 0., 0.), 2, SIZE-16)
    return identity


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=5) as pool:
        for form in pool.map(bake, range(14)):
            print("Creator views", form, flush=True)
