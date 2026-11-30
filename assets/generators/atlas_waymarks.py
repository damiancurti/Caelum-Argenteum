"""Paint small roadside markers from the project's existing display glyphs."""
from io import BytesIO
from pathlib import Path
import struct
import random

from PIL import Image, ImageDraw, PngImagePlugin


def image(root, glyph, category):
    colors={"road":("#374334","#eef1c6"),"branch":("#4d4530","#f2dea7"),
            "site":("#254643","#e0e8c1"),"cross":("#314453","#e4ecd8"),
            "seal":("#47382c","#ffe8ae"),"exit":("#1c4649","#ecd599")}
    paint,ink=colors[category]
    im=Image.new("RGBA",(82,100))
    d=ImageDraw.Draw(im)
    d.polygon([(37,8),(45,8),(44,97),(37,99)],fill="#503b2b")
    d.line([(40,11),(39,95)],fill="#997a50",width=2)
    if category=="seal":
        d.polygon([(7,53),(25,43),(69,48),(76,58),(75,94),(7,93)],fill="#684c31")
        d.rectangle((8,55,74,90),fill=paint,outline="#b39162",width=2)
        d.rectangle((15,57,66,86),outline="#a38152")
        y=72
    else:
        d.rounded_rectangle((2,12,79,66),radius=4,fill="#483527",outline="#332920",width=2)
        d.rounded_rectangle((5,15,76,62),radius=2,fill=paint,outline="#b59765",width=2)
        for x in (9,71):
            for y in (20,57):d.ellipse((x-1,y-1,x+1,y+1),fill="#dcc28c")
        y=39
    if glyph=="arrow":
        d.polygon([(18,y-4),(47,y-4),(47,y-13),(65,y),(47,y+13),(47,y+4),(18,y+4)],fill=ink)
    elif glyph=="circle":d.ellipse((32,y-9,50,y+9),outline=ink,width=3)
    elif glyph=="diamond":d.line([(41,y-11),(53,y),(41,y+11),(29,y),(41,y-11)],fill=ink,width=3)
    elif glyph=="cross":d.line((32,y-9,50,y+9),fill=ink,width=3);d.line((32,y+9,50,y-9),fill=ink,width=3)
    elif glyph.startswith("weight"):
        i=int(glyph[-1]);w=7+i*4
        d.ellipse((37,y-10,45,y-1),outline=ink,width=2)
        d.polygon([(41-w+2,y-3),(41+w-2,y-3),(41+w,y+8),(41-w,y+8)],fill=ink)
    elif glyph.startswith("water"):
        i=int(glyph[-1])
        for bar in range(i+1):
            z=y+6-5*bar
            d.line([(29,z),(34,z-2),(40,z),(46,z-2),(52,z)],fill=ink,width=2)
    elif glyph.startswith("rail"):
        offset=(int(glyph[-1])-1)*10
        for dx in (-4,4):
            d.line([(41+dx,y+9),(41+dx,y),(41+dx+offset,y-9)],fill=ink,width=2)
        for z in (3,7):d.line((35,y+z,47,y+z),fill=ink,width=2)
    else:
        raw=Image.open(root/f"src/fonts/caelumdisplay/{ord(glyph):04X}.png").convert("RGBA")
        mask=raw.getchannel("A");mask=mask.crop(mask.getbbox())
        im.paste(ink,(41-mask.width//2,y-mask.height//2),mask)
    info=PngImagePlugin.PngInfo();info.add(b"grAb",struct.pack(">ii",41,99))
    buf=BytesIO();im.save(buf,"PNG",pnginfo=info);return buf.getvalue()


def signs(root):
    marks="1234abXPEHABCD"
    symbols=list(marks)+["arrow","circle","diamond","cross"]
    for i,glyph in enumerate(symbols):
        category=("exit" if glyph=="arrow" else "seal" if i>=15 else
                  "road" if i<4 else "branch" if i<6 else "site" if i<10 else "cross")
        yield f"src/sprites/caelum/atlas/ATWM{chr(65+i)}0.png",image(root,glyph,category)
    for family,code in (("weight","ATWG"),("water","ATWL"),("rail","ATRL")):
        for i in range(3):
            yield f"src/sprites/caelum/atlas/{code}{chr(65+i)}0.png",image(root,family+str(i),"seal")
    for code,lunar in (("CAATNITE",False),("CAATLUNA",True)):
        yield f"src/graphics/ca_atlas/{code}.png",night_sky(lunar)


def night_sky(lunar):
    # Native wrapping sky cylinders use a fully opaque, seam-matched background.
    width,height=1024,256
    im=Image.new("RGB",(width,height));draw=ImageDraw.Draw(im)
    zenith,horizon=((2,3,8),(8,11,20)) if lunar else ((6,12,24),(41,50,68))
    for y in range(height):
        t=min(1,y/(height*.75))
        color=tuple(round(a+(b-a)*t) for a,b in zip(zenith,horizon))
        draw.line((0,y,width-1,y),fill=color)
    rng=random.Random(937+int(lunar))
    for i in range(width//2):
        x,y=rng.randrange(width),rng.randrange(height)
        value=rng.randrange(62,186)
        draw.point((x,y),fill=(value,value,min(255,value+12)))
    buf=BytesIO();im.save(buf,"PNG");return buf.getvalue()
