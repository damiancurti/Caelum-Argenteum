"""Photograph actual atlas machinery under campaign lighting."""
import argparse
from pathlib import Path
import zipfile
from PIL import Image, ImageDraw
from run_layouts import run

CASES = [
    ("CAAT05", "Market scale", 0, 106, 95, 55, 36),
    ("CAAT15", "Cordoba mill", 10, 148, 136, 84, 53),
    ("CAAT36", "Rail turntable", 0, 215, 170, 84, 43),
    ("CAAT78", "Lunar departure", 0, 178, 145, 94, 26),
]

PROBE = '''class Atlas937Camera : Actor
{
    Default { Radius 1; Height 1; +NOINTERACTION +NOGRAVITY }
}
class Atlas937Photograph : EventHandler
{
    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name!="atlas937_camera" && e.Name!="atlas937_operate")return;
        let user=players[e.Player].mo;
        let rig=CaelumAtlasApparatus(ActorIterator.Create(33400+e.Args[0],"CaelumAtlasApparatus").Next());
        if(rig==null || user==null)return;
        if(e.Name=="atlas937_operate"){rig.Operate();return;}
        @CAMERA_TABLE@
        int i=e.Args[1];vector3 point=rig.Pos+(xs[i],ys[i],zs[i]);
        let cam=Actor.Spawn("Atlas937Camera",point,NO_REPLACE);
        if(cam==null)return;
        cam.Angle=cam.AngleTo(rig);
        cam.Pitch=-atan2(rig.Pos.Z+targets[i]-cam.Pos.Z,cam.Distance2D(rig));
        user.player.Camera=cam;
        Console.Printf("ATLAS937 PHOTO %s frame=%d",level.MapName,rig.frame);
    }
}'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(exist_ok=True, parents=True)
    probe = out / "photo.pk3"
    camera_table="\n".join(
        f"static const double {key}[]={{"+",".join(str(case[i]) for case in CASES)+"};"
        for i,key in enumerate(("xs","ys","zs","targets"),3)
    )
    with zipfile.ZipFile(probe, "w") as archive:
        archive.writestr("ZSCRIPT", 'version "4.14.2"\n' + PROBE.replace("@CAMERA_TABLE@",camera_table))
        archive.writestr("MAPINFO", 'gameinfo { AddEventHandlers="Atlas937Photograph" }\n')
    sheet = Image.new("RGB", (880,388), (28,26,24))
    draw = ImageDraw.Draw(sheet)
    for index,(name,label,station,*_) in enumerate(CASES):
        folder = out / name
        commands = (
            f"screenblocks 12; r_drawplayersprites false; wait 145; netevent atlas937_camera {station} {index}; "
            f"wait 80; screenshot before.png; wait 10; netevent atlas937_operate {station}; "
            "wait 150; screenshot after.png; wait 10; quit"
        )
        result = run(args.game.resolve(),folder,["+map",name],commands,[probe])
        if f"ATLAS937 PHOTO {name}" not in result:
            raise RuntimeError(f"Camera did not acquire the apparatus in {name}")
        for row,image_name in enumerate(("before.png","after.png")):
            picture = Image.open(folder/image_name).convert("RGB")
            width,height = picture.size
            picture = picture.crop((int(width*.21),int(height*.14),int(width*.79),int(height*.86)))
            picture.thumbnail((218,166))
            left=index*220+(220-picture.width)//2
            top=row*194
            sheet.paste(picture,(left,top))
            draw.text((index*220+6,top+168),label+(" / entry" if row==0 else " / operated"),fill="#eedcb2")
    sheet.save(out/"apparatus.jpg",quality=90)


if __name__=="__main__":
    main()
