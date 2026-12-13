"""Paint each registered first-person layer, preserving its original alpha and PNG offsets."""
import argparse
from io import BytesIO
from functools import lru_cache
from hashlib import sha256
import re
import struct

import numpy as np
from PIL import Image, ImageFilter, PngImagePlugin

from refine_model_materials import SRC, OUTPUT, MATERIALS, surface_relief


def sources():
    for directory in ("graphics/caelum/appearance/hands","sprites/caelum/first_person",
                      "graphics/caelum/first_person","graphics/caelum/shotgun","graphics/caelum/bolas",
                      "graphics/caelum/utility_staff"):
        for p in sorted((SRC/directory).rglob("*.png")):
            if directory.endswith("shotgun") and p.stem in ("icons","world"):
                continue
            hand="hands" in p.parts or p.stem.startswith(("FH","hand")) or p.stem in ("closed_fists","bow_left_grip")
            yield p,hand
    for prefix in ("RHND","LHND","RFNG","DSWD","DSHD"):
        for path in sorted((SRC/"sprites").glob(prefix+"?0.png")):
            yield path,prefix in ("RHND","LHND","RFNG")


@lru_cache(maxsize=16)
def swatch(name):
    p=OUTPUT/"models/caelum/players/b0.png"
    with Image.open(p) as skin:
        i=MATERIALS.index(name)
        tile=skin.crop((i%8*48,i//8*48,(i%8+1)*48,(i//8+1)*48))
        rgb=np.asarray(tile.convert("RGB"),dtype="f")
        return rgb-rgb.mean(axis=1,keepdims=True)


def paint_layer(source,hand,weapon=False):
    image=source.convert("RGBA")
    area=image.getbbox()
    if not area:
        return image
    tile=image.crop(area)
    a=np.array(tile)
    rgb=a[:,:,:3].astype("f")
    smooth=np.array(tile.convert("RGB").filter(ImageFilter.MedianFilter(3)),dtype="f")
    y,x=np.ogrid[:tile.height,:tile.width]
    tone=rgb@[.2126,.7152,.0722]
    soft=smooth@[.2126,.7152,.0722]
    # Paint in value groups with a short rolloff on the shadow side. Original
    # skin/ fur selection, patina and the coloured tiers retain their hue.
    levels=np.array([0,22,39,58,79,103,130,158,185,210,232,247,255])
    idx=np.abs(soft[:,:,None]-levels).argmin(2)
    target=.58*levels[idx]+.42*soft
    relight=target-tone+.30*(tone-soft)
    result=.78*rgb+.22*smooth+relight[:,:,None]
    if hand:
        height,width=tone.shape
        gy,gx=np.gradient(soft) if min(height,width)>1 else (np.zeros_like(soft),np.zeros_like(soft))
        # The ridges are painted on each finger's own mask. Nothing extends
        # beyond it when the foreground layer closes over the separate grip.
        edge=np.clip(-gx*.40-gy*.46,-8,10)
        lit=np.clip((target-95)/115,0,1)
        result+=edge[:,:,None]+lit[:,:,None]*np.array([4.,1.,-4.])
    else:
        # Parameterize the existing projected part along its main axis. This
        # keeps the engraving lengthwise on blades and the seam across grips.
        yy,xx=np.nonzero(a[:,:,3]>96)
        if len(xx)>2:
            cov=np.cov(xx,yy)
            axis=np.linalg.eigh(cov)[1][:,-1]
        else:
            axis=(1.,0.)
        along=x*axis[0]+y*axis[1]
        across=-x*axis[1]+y*axis[0]
        u=((along-along.min())*47/max(1.,along.max()-along.min())).astype(int)
        v=((across-across.min())*47/max(1.,across.max()-across.min())).astype(int)
        warm=(rgb[:,:,0]>rgb[:,:,2]*1.24)&(rgb[:,:,0]>rgb[:,:,1]*1.12)
        grain=np.where(warm[:,:,None],swatch("leather")[v,u],swatch("metal")[v,u])
        # Painted bevels and leather tooling follow both the original light
        # and the material relief drawn into the corresponding model cell.
        result+=.70*grain+np.clip((tone-soft)*.30,-9,10)[:,:,None]
        if weapon:
            # Follow the same along/across coordinates as the original painted strokes.
            # Keep saturated ribbons, gems and enchantment colours clear of steel grain.
            muted = rgb.max(axis=2) - rgb.min(axis=2) < 38
            steel = surface_relief("chased", (48, 48))[v, u]
            grip = surface_relief("wood", (48, 48))[v, u]
            detail = np.where(muted, steel, np.where(warm, grip, 0))
            result += (detail * 20)[:, :, None]
    a[:,:,:3]=np.clip(np.rint(result),0,255).astype(np.uint8)
    image.paste(Image.fromarray(a),area)
    if not np.array_equal(np.asarray(image.getchannel("A")),np.asarray(source.convert("RGBA").getchannel("A"))):
        raise ValueError("Layer coverage changed")
    return image


def chunks(data):
    pos=8
    while pos+12<=len(data):
        n,tag=struct.unpack_from(">I4s",data,pos)
        if tag in (b"grAb",b"alPh"):
            yield tag,data[pos+8:pos+8+n]
        pos+=12+n


def main(check=False):
    count=0
    for p,hand in sources():
        data=p.read_bytes()
        with Image.open(BytesIO(data)) as im:
            weapon = not hand and p.parent.name != "shields" and not p.name.startswith("DSHD")
            out=paint_layer(im,hand,weapon)
        info=PngImagePlugin.PngInfo()
        for key,value in chunks(data):
            info.add(key,value)
        stream=BytesIO()
        out.save(stream,"PNG",pnginfo=info,compress_level=6)
        target=OUTPUT/p.relative_to(SRC)
        if check:
            if target.read_bytes()!=stream.getvalue():
                raise ValueError(f"Stale first-person artwork: {target}")
        else:
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(stream.getvalue())
        count+=1
    print(f"{count} independent first-person layers, unchanged alpha and origin chunks")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    main(parser.parse_args().check)
