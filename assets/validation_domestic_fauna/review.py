"""Review the released domestic meshes and coatings from a fixed studio camera."""
import math
import sys
import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/"assets/generators"))
from generate_domestic_fauna import entries
from render_native_sprites import render, mesh


def contact_sheet(output):
    font=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",15)
    board=Image.new("RGB",(1120,850),(204,194,171))
    draw=ImageDraw.Draw(board)
    for i,(kind,key,es,en,palette,skin,bank) in enumerate(entries()):
        x,y=(i%4)*280,(i//4)*170
        shape=f"models/caelum/fauna/{kind.lower()}.md3"
        height=max(s.positions[0][:,2].max() for s in mesh(shape))
        parts=[(shape,"models/caelum/fauna/"+skin,{},0,(1,1,1))]
        im,_,_=render(parts,math.radians(-68),math.radians(7),density=145/height,ceiling=248)
        board.paste(im,(x+(280-im.width)//2,y+147-im.height),im)
        draw.text((x+140,y+157),es,fill=(40,34,27),font=font,anchor="mm")
    output.parent.mkdir(parents=True,exist_ok=True)
    board.save(output)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures",type=Path,help="Directory of native FAUNARIO review screenshots.")
    parser.add_argument("--sprite-captures",type=Path,help="Optional native sprite gallery for a paired contact sheet.")
    parser.add_argument("--output",type=Path,default=ROOT/"build/domestic/appearances.jpg")
    args=parser.parse_args()
    if args.captures:
        paired=args.sprite_captures is not None
        columns=2 if paired else 4
        width=550 if paired else 280
        header=24 if paired else 0
        board=Image.new("RGB",(columns*width,20//columns*152+header),(50,48,43))
        draw=ImageDraw.Draw(board)
        font=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",15)
        if paired:
            for column in range(columns):
                for mode,name in enumerate(("Modelo 3D","Sprite")):
                    draw.text((column*width+width*(.25+mode*.5),13),name,fill=(246,235,208),font=font,anchor="mm")
        for i,(_kind,_key,es,_en,*_) in enumerate(entries()):
            x,y=(i%columns)*width,(i//columns)*152+header
            directories=(args.captures,args.sprite_captures) if paired else (args.captures,)
            cell=width//len(directories)
            for mode,directory in enumerate(directories):
                with Image.open(directory/f"animal{i+13}-2.png") as frame:
                    w,h=frame.size
                    # The gallery centres each chosen resident at the optical axis.
                    crop=frame.crop((w*.30,h*.23,w*.70,h*.71))
                    crop.thumbnail((cell-3,127))
                    board.paste(crop,(x+mode*cell+(cell-crop.width)//2,y+1))
            draw.text((x+width//2,y+140),f"{i+13}  {es}",fill=(246,235,208),font=font,anchor="mm")
        board.save(args.output)
    else:
        contact_sheet(args.output)
