"""Check placed encounter bodies and photograph the atlas regions in the standalone campaign."""
import argparse
import json
from pathlib import Path
import re
import sys
import zipfile
from PIL import Image, ImageDraw, ImageFont
from run_layouts import ROOT, run

sys.path.insert(0, str(ROOT/"assets/generators"))
from campaign_atlas import destinations

PROBE = '''class Atlas937Landscape : EventHandler
{
    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name!="atlas937_survey")return;
        let user=CaelumPlayer(players[e.Player].mo);
        let journal=CaelumAtlasSite.Journal();
        if(user==null || journal==null)return;
        int number=journal.args[0];
        String expected=CaelumAtlasLayoutData.Opponent(number);
        if(expected!="")
        {
            for(int i=0;i<48;i++)
            {
                let spot=CaelumAtlasSite(ActorIterator.Create(32000+i,"CaelumAtlasSite").Next());
                if(spot==null || spot.args[1]!=CaelumAtlasSite.ENCOUNTER || spot.args[3]!=0)continue;
                user.SetOrigin(spot.Pos+(0,-40,0),false);
                user.Angle=90;user.Pitch=0;user.Vel=(0,0,0);spot.Used(user);break;
            }
        }
        let body=journal.Opponent;
        bool matched=expected==""?body==null:body!=null && body.GetClassName()==expected;
        String label="unassigned";if(body!=null)label=body.GetClassName();
        Console.Printf("ATLAS937 SURVEY %s %s %s",level.MapName,matched?"PASS":"FAIL",label);
        let first=ActorIterator.Create(32001).Next();let next=ActorIterator.Create(32002).Next();
        if(first==null || next==null)return;
        double heading=first.AngleTo(next);
        user.bInvulnerable=true;user.SetOrigin(first.Pos+(Cos(heading)*124-Sin(heading)*32,Sin(heading)*124+Cos(heading)*32,0),false);
        user.SetOrigin((user.Pos.X,user.Pos.Y,user.FloorZ),false);user.Vel=(0,0,0);
        user.Angle=heading;user.Pitch=6;
    }
}'''


def photograph_regions(game,out,photos):
    # The first two campaign regions retain the existing mansion and sewers.
    for name in ("MAP01","MAP02"):
        if next(out.glob("*/"+name+".png"),None) is None:
            run(game,out/("opening-"+name),["+map",name],
                f"screenblocks 12; r_drawplayersprites false; wait 85; screenshot {name}.png; wait 8; quit")
    photos={"LI":"MAP01","AL":"MAP02",**photos}
    region_names={row["region_id"]:row["region"] for row in destinations(ROOT)}
    try:
        font=ImageFont.truetype("segoeui.ttf",13)
    except OSError:
        font=ImageFont.truetype("DejaVuSans.ttf",12)
    keys=list(photos)
    for offset in range(0,len(keys),10):
        sheet=Image.new("RGB",(1100,338),(31,29,26))
        draw=ImageDraw.Draw(sheet)
        for i,region in enumerate(keys[offset:offset+10]):
            name=photos[region]
            image=Image.open(next(out.glob("*/"+name+".png"))).convert("RGB")
            w,h=image.size
            image=image.crop((w*.08,h*.09,w*.92,h*.88))
            image.thumbnail((218,125))
            x,y=(i%5)*220,(i//5)*169
            sheet.paste(image,(x+(220-image.width)//2,y))
            draw.text((x+8,y+128),region_names[region],fill="#f1e5c8",font=font)
            draw.text((x+8,y+144),name,fill="#b8b3a8",font=font)
        sheet.save(out/f"regions-{offset//10+1}.jpg",quality=88)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--regions-only",action="store_true",help="Inspect one native view per authored region")
    parser.add_argument("--assemble",action="store_true",help="Reassemble completed region views and capture any missing opening views")
    args=parser.parse_args()
    out=args.out.resolve()
    out.mkdir(exist_ok=True,parents=True)
    records=list(json.loads((ROOT/"assets/campaign/ATLAS_LAYOUTS.json").read_bytes()).items())
    atlas={item["numero"]:item for item in destinations(ROOT)}
    photos={}
    for name,data in records:
        region=atlas[data["sheet"]]["region_id"]
        photos.setdefault(region,name)
    if args.assemble:
        photograph_regions(args.game.resolve(),out,photos)
        return
    if args.regions_only:
        records=[row for row in records if row[0] in photos.values()]
    probe=out/"survey.pk3"
    with zipfile.ZipFile(probe,"w") as z:
        z.writestr("ZSCRIPT",'version "4.14.2"\n'+PROBE)
        z.writestr("MAPINFO",'gameinfo { AddEventHandlers="Atlas937Landscape" }\n')
    result={}
    for start in range(0,len(records),10):
        group=records[start:start+10]
        folder=out/group[0][0]
        commands=["screenblocks 12","r_drawplayersprites false"]
        for i,(name,_) in enumerate(group):
            if i:commands.append(f"map {name}")
            commands.extend(["wait 70","netevent atlas937_survey","wait 16"])
            if name in photos.values():commands.extend([f"screenshot {name}.png","wait 4"])
        log=run(args.game.resolve(),folder,["+map",group[0][0]],"; ".join([*commands,"quit"]),[probe],timeout=360)
        for name,_ in group:
            lines=re.findall(r"^ATLAS937 SURVEY "+name+r" (PASS|FAIL) (\w+)",log,re.M)
            result[name]={"passed":len(lines)==1 and lines[0][0]=="PASS","actor":lines[0][1] if lines else None}
        (out/"results.json").write_text(json.dumps(result,indent=2)+"\n")
    photograph_regions(args.game.resolve(),out,photos)
    if not all(r["passed"] for r in result.values()):raise SystemExit(1)


if __name__=="__main__":
    main()
