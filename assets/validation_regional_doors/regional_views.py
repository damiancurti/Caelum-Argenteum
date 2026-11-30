"""Build a contact sheet from the native street view in each restored settlement."""
import argparse
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/"assets/generators"))
from campaign_atlas import destinations


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    visits = json.loads(Path(__file__).with_name("visits.json").read_bytes())
    rows = [row for row in destinations(ROOT) if row["numero"] != 3 and str(row["numero"]) in visits]
    columns = 3
    width, height = 338, 178
    canvas = Image.new("RGB", (columns*(width+8)+4, 39+((len(rows)+columns-1)//columns)*(height+29)), "#202222")
    draw = ImageDraw.Draw(canvas)
    draw.text((8, 6), "Recovered urban house entrances", font=ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf",20), fill="white")
    font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",16)
    for i, row in enumerate(rows):
        visit = visits[str(row["numero"])]
        name, unit, distance = visit["map"], visit["unit"], visit["distance"]
        with Image.open(args.directory/name/f"view-{unit}-{distance}-0.png") as frame:
            w, h = frame.size
            top, bottom = .10*h, .90*h
            half = min(w/2,(bottom-top)*width/(2*height))
            crop = frame.crop((w/2-half,top,w/2+half,bottom)).resize((width,height), Image.Resampling.LANCZOS)
        x = 5+(i%columns)*(width+8)
        y = 38+(i//columns)*(height+29)
        canvas.paste(crop, (x,y))
        label = f'{row["numero"]:02}  {row["titulo"]}  -  {unit}'
        while draw.textlength(label, font=font) > width-4:
            font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", font.size-1)
        draw.text((x+2, y+height+1), label, font=font, fill="white")
        font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",16)
    canvas.save(args.output, quality=88, optimize=True)


if __name__ == "__main__":
    main()
