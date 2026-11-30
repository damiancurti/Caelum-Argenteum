"""Embroider authored cloth UV cells and leave the other atlas pixels intact."""
import argparse
import hashlib
from io import BytesIO
import json
from pathlib import Path

from PIL import Image, ImageDraw

ROOT=Path(__file__).resolve().parents[2]
ART=ROOT/"assets/source/art"
# Garment materials have been checked against the named shapes. Materials also
# used for skin, body paint, fur, feathers and petals are deliberately excluded.
COLLECTIONS={
    "witch_figures_817": (("dark","poncho","rags","apron"),"vine",("#ba9170","#82555c")),
    "beast_men_680": (("cloth",),"chevron",("#b89765","#614e40")),
    "austral_figures_815": (("cloth",),"step",("#c4ad84","#765b49")),
    "bestiary_figures_821": (("rags","burlap"),"stitch",("#9e8d71","#654f3e")),
    "land_figures_819": (("poncho",),"step",("#d2b785","#7d4338")),
    "forest_guardians_813": (("leaf_cloth",),"vine",("#c1ad72","#61724e")),
    "distinct_forms_822": (("linen",),"stitch",("#b7aa7d","#6d7c78")),
    "guardians_698": (("sash","linen"),"chevron",("#c3a35e","#937660")),
}

def bounds(design,key,size):
    material=design["materials"][key]
    if "uv_rect" in material:
        left,top,right,bottom=material["uv_rect"]
    else:
        col,row=material["tile"]
        cols,rows=design["atlas"]["columns"],design["atlas"]["rows"]
        left,top,right,bottom=col/cols,row/rows,(col+1)/cols,(row+1)/rows
    return tuple(round(value*size[i%2]) for i,value in enumerate((left,top,right,bottom)))

def embroider(tile, motif, colors):
    # Continuous hand-laid repeat on the weft. The broad edge is readable
    # in play; broken highlights preserve the underlying fibre and folds.
    tile=tile.convert("RGBA")
    w,h=tile.size
    ink=Image.new("RGBA",tile.size)
    pen=ImageDraw.Draw(ink)
    thread=max(2,round(h*.014))
    step=w/5
    line=round(h*.72)
    for y,c in ((.58,colors[1]),(.60,colors[0]),(.85,colors[0]),(.87,colors[1])):
        pen.line([(0,h*y),(w,h*y)],fill=c,width=thread)
    for i in range(-1,6):
        x=i*step
        def path(points,color,width=thread):
            pen.line([(round(x+u*step),round(line+v*h)) for u,v in points],fill=color,width=width,joint="curve")
        if motif=="vine":
            path([(0,.035),(.32,-.036),(.62,-.035),(1,.035)],colors[0])
            for u in (.23,.52,.82):
                path([(u,0),(u+.08,-.055),(u+.17,-.071),(u+.12,-.022),(u,0)],colors[0])
                path([(u+.05,0),(u+.18,.061),(u+.23,.055)],colors[1])
        elif motif=="step":
            path([(0,.077),(.18,.077),(.18,.031),(.34,.031),(.34,-.036),(.49,-.036),(.49,-.078),
                  (.62,-.078),(.62,-.036),(.78,-.036),(.78,.031),(1,.031)],colors[0],thread+1)
        elif motif=="chevron":
            for v,color in ((-.04,colors[1]),(.02,colors[0])):
                path([(0,v+.042),(.5,v-.043),(1,v+.042)],color,thread+1)
        else:
            path([(.07,.051),(.27,-.046)],colors[0])
            path([(.4,-.046),(.6,.051)],colors[1])
            path([(.7,.05),(.90,-.05)],colors[0])
    stitched=Image.alpha_composite(tile,ink)
    return Image.blend(tile,stitched,.78)

def export(group, config, *, install):
    folder=ART/group
    spec=json.loads((folder/"ANIMATION.json").read_bytes())
    info=next(iter(spec["species"].values()))
    design=json.loads((ROOT/info["design"]).read_bytes())
    keyset,motif,colors=config
    base=folder/("materials-v2.png" if group=="beast_men_680" else "materials.png")
    # The named base is the previously approved full-resolution atlas.
    with Image.open(base) as original:
        atlas=original.convert("RGBA")
    windows={}
    for key in keyset:
        rect=bounds(design,key,atlas.size)
        windows[key]=rect
        atlas.paste(embroider(atlas.crop(rect),motif,colors),rect)
    target=folder/"embroidered"/"materials.png"
    buf=BytesIO();atlas.save(buf,format="PNG",compress_level=9)
    data=buf.getvalue()
    if install:
        target.parent.mkdir(exist_ok=True);target.write_bytes(data)
    elif not target.exists() or target.read_bytes()!=data:
        raise ValueError("Stale textile atlas: "+str(target))
    return {"source":base.relative_to(ROOT).as_posix(),"source_sha256":hashlib.sha256(base.read_bytes()).hexdigest(),
            "output":target.relative_to(ROOT).as_posix(),"output_sha256":hashlib.sha256(data).hexdigest(),
            "motif":motif,"garment_cells":windows}

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install",action="store_true")
    args=parser.parse_args()
    summary={key:export(key,value,install=args.install) for key,value in COLLECTIONS.items()}
    manifest=ART/"enemy_textiles_968"/"PROVENANCE.json"
    data=(json.dumps({"issue":968,"artist":"Original Caelum palettes and embroidery; generated from the retained material sources.","collections":summary},indent=2)+"\n").encode()
    if args.install:
        manifest.parent.mkdir(exist_ok=True);manifest.write_bytes(data)
    elif manifest.read_bytes()!=data:
        raise ValueError("Stale garment provenance")
    print(f"{len(summary)} material atlases verified")
