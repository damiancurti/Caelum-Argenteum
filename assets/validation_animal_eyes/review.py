"""Photograph five actual game models head-on, from the side and from three quarters."""
import argparse
import json
from pathlib import Path
import sys
import zipfile
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/"assets/validation_v5_18_27"),str(ROOT/"assets/validation_v5_18_22")]
import exhibit
from run_layouts import run

SUBJECTS={1:"Carpincho",2:"Ñandú",3:"Guanaco",4:"Toro",6:"Caballo"}
PROBE='''
class Animal967Camera : Actor { Default { +NOGRAVITY +NOINTERACTION } States {Spawn: TNT1 A -1; Stop;} }
class Animal967Guide : EventHandler
{
    Actor eye;
    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name!="animal967" || level.MapName!="FAUNARIO")return;
        int i=e.Args[0];int a=e.Args[1];
        let subject=ActorIterator.Create(300+i).Next();
        if(!subject)return;
        subject.angle=0;subject.SetState(subject.FindState('Spawn'));subject.tics=-1;
        static const double fx[]={0,22,16,20,40,0,29};
        static const double fz[]={0,15.5,40.5,42.3,27.5,0,42.5};
        static const double distance[]={0,25,14,18,35,0,21};
        vector3 target=subject.Pos+(fx[i],0,fz[i]);
        double angle=a==0?270:a==1?303:339;
        double d=distance[i];
        if(!eye)eye=Actor.Spawn('Animal967Camera',target,NO_REPLACE);
        eye.SetOrigin(target+(cos(angle)*d,sin(angle)*d,0),false);
        eye.Angle=angle+180;eye.Pitch=0;players[e.Player].Camera=eye;
        Console.Printf("EYE967 subject=%d angle=%d",i,a);
    }
}
'''


def capture(game,out,baseline=False):
    out.mkdir(parents=True,exist_ok=True)
    exhibit.OUT=out
    exhibit.build(game)
    extra=out/"eyes.pk3"
    with zipfile.ZipFile(extra,"w",compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("ZSCRIPT",'version "4.14.2"\n'+PROBE)
        z.writestr("MAPINFO",'gameinfo { AddEventHandlers="Animal967Guide" }')
        if not baseline:
            for name in ("fauna/capybara","fauna/rhea","fauna/guanaco","vehicles/riding_horse"):
                member=f"models/caelum/{name}.md3"
                z.write(ROOT/"src"/member,member)
    commands=["wait 40","r_drawplayersprites false","crosshair 0","screenblocks 12","fov 48","con_notifytime 0"]
    for i in SUBJECTS:
        for a in range(3):
            commands.extend([f"netevent animal967 {i} {a}","wait 4",f"screenshot animal{i}-{a}.png","wait 2"])
    commands.append("quit")
    folder=out/"views"
    log=run(game,folder,["+map","FAUNARIO"],"; ".join(commands),[out/"faunario.pk3",extra])
    if sum(s.startswith("EYE967") for s in log.splitlines())!=15:raise ValueError("Missing native eye views")
    sheet=Image.new("RGB",(900,5*194),(35,31,28))
    draw=ImageDraw.Draw(sheet)
    for row,(i,label) in enumerate(SUBJECTS.items()):
        for a in range(3):
            im=Image.open(folder/f"animal{i}-{a}.png").convert("RGB")
            im.thumbnail((300,169))
            sheet.paste(im,(300*a,194*row))
        draw.text((10,194*row+171),label,fill=(244,235,216),font=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",15))
    sheet.save(out/"contact.jpg",quality=93)


def compare(before,after,path):
    anchors={1:(.52,.54),2:(.505,.53),3:(.515,.51),6:(.52,.54),4:(.46,.62)}
    image=Image.new("RGB",(600,5*129+38),(31,30,29));draw=ImageDraw.Draw(image)
    font=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",16)
    for column,(folder,version) in enumerate(((before,"5.18.30"),(after,"5.18.38"))):
        draw.text((15+column*300,8),version,fill="white",font=font)
        for row,(i,(px,py)) in enumerate(anchors.items()):
            frame=Image.open(folder/"views"/f"animal{i}-0.png").convert("RGB")
            x,y=int(px*frame.width),int(py*frame.height)
            eye=frame.crop((x-117,y-46,x+117,y+46)).resize((300,113),Image.Resampling.LANCZOS)
            image.paste(eye,(column*300,38+row*129))
            draw.text((column*300+8,43+row*129),SUBJECTS[i],fill="#fff3d7",font=font,stroke_width=1,stroke_fill="#4c382b")
    image.save(path,quality=90)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game",type=Path);parser.add_argument("out",type=Path)
    parser.add_argument("--baseline",action="store_true")
    args=parser.parse_args()
    capture(args.game.resolve(),args.out.resolve(),args.baseline)
