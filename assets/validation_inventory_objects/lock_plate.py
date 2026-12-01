"""Collect the native lock-world screenshots and their matching real Journal rows."""
import argparse
import json
from pathlib import Path
import re

import numpy as np
from PIL import Image, ImageDraw
from measure import read, runs


def plate(directory, world, target):
    cases = json.loads((directory / "cases.json").read_bytes())
    log = (directory / "engine.log").read_text("utf8", errors="replace")
    records = {int(index):int(row) for index,row in re.findall(r"ART1013 PASS i=(\d+).*? row=(\d+)", log)}
    marker = read(directory / "ref-1.png")
    ink = (marker[:, :, 0] > 245) & (marker[:, :, 1] < 10) & (marker[:, :, 2] > 245)
    ink[:12] = False
    xs, ys = runs(ink.any(axis=0)), runs(ink.any(axis=1))
    sheet = Image.new("RGB", (880, 542), (7, 13, 21))
    labels = ImageDraw.Draw(sheet)
    selected = [("Medium padlock", "CaelumLockItem", 1), ("Matching key", "CaelumLockItem", 4),
                ("Lock picks", "CaelumLockItem", 6), ("Silver key", "CaelumSilverKey", None)]
    for i, (title, actor, subtype) in enumerate(selected):
        index = next(index for index, case in enumerate(cases)
                     if case["cls"] == actor and (subtype is None or case["typ"] == subtype))
        row = records[index]
        col, top = (i % 2) * 440, (i // 2) * 271
        with Image.open(world / f"world-{i}.png") as full:
            w, h = full.size
            photo = full.crop((int(w*.22),int(h*.21),int(w*.78),int(h*.73)))
            photo.thumbnail((430,194), Image.Resampling.LANCZOS)
            sheet.paste(photo,(col + (440-photo.width)//2,top+20))
        labels.text((col+8,top+3), title,fill=(220,213,181))
        with Image.open(directory / f"item-{index:03}.png") as full:
            x, y = xs[0][0], ys[row][0]
            tile=full.crop((x-1,y-1,min(x+420,full.width),ys[row][1]+1))
            sheet.paste(tile.convert("RGB"),(col+8,top+217))
    sheet.save(target,quality=94)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rows",type=Path)
    parser.add_argument("world",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    plate(args.rows,args.world,args.output)
