"""Compose matched street, interior entry and return captures for the two reported destinations."""
import argparse
import json
from pathlib import Path

from PIL import Image,ImageDraw,ImageFont,ImageOps


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--previous-frames",type=Path,help="Folder containing the release street captures")
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    views=json.loads(Path(__file__).with_name("visits.json").read_bytes())
    cell=(360,205)
    page=Image.new("RGB",(cell[0]*4+26,84+2*(cell[1]+43)),"#242728")
    draw=ImageDraw.Draw(page)
    font=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",16)
    title=ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf",19)
    columns=("5.18.41 street","Framed 3D door at the same point","Dedicated interior after Use","Native street return")
    for i,label in enumerate(columns):draw.text((7+i*(cell[0]+5),7),label,font=title,fill="white")
    for i,(sheet_number,view) in enumerate(views.items()):
        name=view["map"];sheet=int(sheet_number);d=args.folder
        new=next(path for path in d.glob(f"live-{sheet}-*") if (path/f'view-{view["unit"]}-{view["distance"]}-{view["turn"]}.png').is_file())
        images=[(args.previous_frames or d)/f"previous-{sheet}"/("point-"+"-".join(map(str,view["street"]))+".png"),
                new/f'view-{view["unit"]}-{view["distance"]}-{view["turn"]}.png',new/f'inside-{view["unit"]}.png',new/f'return-{view["unit"]}.png']
        y=43+i*251
        for col,imgpath in enumerate(images):
            with Image.open(imgpath) as img:
                w,h=img.size
                cropped=img.crop((.09*w,.10*h,.91*w,.89*h))
                page.paste(ImageOps.fit(cropped,cell,method=Image.Resampling.LANCZOS),(5+col*(cell[0]+5),y))
        draw.text((7,y+cell[1]+3),f"Atlas {sheet} / {name} / UH{sheet:02}{view['unit']:03}  -  "+("El paraje del Nahuel Huapi" if sheet==55 else "Los mallines de la cordillera"),font=font,fill="white")
    page.save(args.output,quality=89,optimize=True)


if __name__=="__main__":main()
