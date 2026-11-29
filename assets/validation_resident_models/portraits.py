"""Photograph real resident models from the front and rear and assemble the author's comparison."""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from check import CAST, native, package


def portraits(game,folder,overlays):
    folder.mkdir(exist_ok=True,parents=True)
    probe=package(folder,spectator=True)
    steps=["wait 30","netevent resident_stage 0","wait 14","netevent resident_card 0","wait 10"]
    for side in range(2):
        for i in range(len(CAST)):
            steps.extend((f"netevent resident_focus {i} {side}","wait 8",f"screenshot portrait-{i}-{side}.png","wait 3"))
    steps.append("quit")
    native(game,folder,["+map","RES978"],steps,[*overlays,probe])
    names=("Argento","Caella","Ronnie","Rulo","Unitario","Federal","Bestia","Tarot","Palomo")
    for side in range(2):
        sheet=Image.new("RGB",(750,810),(27,25,25));pen=ImageDraw.Draw(sheet)
        for i,name in enumerate(names):
            pic=Image.open(folder/f"portrait-{i}-{side}.png").convert("RGB")
            w,h=pic.size
            pic=pic.crop((w*.32,h*.18,w*.68,h*.85))
            pic.thumbnail((246,235))
            x=(i%3)*250;y=(i//3)*270
            sheet.paste(pic,(x+(250-pic.width)//2,y))
            pen.text((x+12,y+242),name,font=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",16),fill="#efddc2")
        sheet.save(folder/("front.jpg" if side==0 else "rear.jpg"),quality=92,optimize=True)


def contact_sheet(folder,destination):
    names=("Argento","Caella","Ronnie","Rulo","Unitario","Federal","Bestia","Tarot","Palomo")
    sheet=Image.new("RGB",(936,774),(31,29,28))
    draw=ImageDraw.Draw(sheet)
    font=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",17)
    for i,label in enumerate(names):
        x=(i%3)*312;y=(i//3)*258
        for side in range(2):
            with Image.open(folder/f"portrait-{i}-{side}.png") as raw:
                w,h=raw.size
                portrait=raw.convert("RGB").crop((w*.389,h*.20,w*.611,h*.87))
                portrait.thumbnail((150,223))
                sheet.paste(portrait,(x+side*152+(152-portrait.width)//2,y))
        draw.text((x+7,y+227),label,font=font,fill="#f5e4cb")
    sheet.save(destination,quality=86,optimize=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game",type=Path,required=True);parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--overlay",type=Path,action="append",default=[])
    args=parser.parse_args();folder=args.out.resolve()
    portraits(args.game.resolve(strict=True),folder,[p.resolve(strict=True) for p in args.overlay])
    contact_sheet(folder,folder/"resident-views.jpg")
