"""Use real street doors and trace roofs, windows and sills in a generated campaign house."""
import argparse
import json
from pathlib import Path
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/"assets/generators"),str(ROOT/"assets/validation_v5_18_22")]
from atlas_terrain import geometry
from read_campaign_plans import read
from run_layouts import run

SCRIPT=r'''class AtlasHouseProbe : EventHandler
{
    vector3 Hinge,Dir,Inward,Mid,Eye;
    vector3 Window,Inside;
    int Failures;
    void Check(bool ok,String label){if(!ok)Failures++;Console.Printf("HOUSE941 %s %s",ok?"PASS":"FAIL",label);}
    bool Trace(CaelumPlayer u,vector3 point,double yaw,double pitch,double length)
    {FLineTraceData hit;return u.LineTrace(yaw,length,pitch,TRF_ABSPOSITION|TRF_THRUACTORS,point.Z,point.X,point.Y,hit);}
    override void NetworkProcess(ConsoleEvent e)
    {
        let u=CaelumPlayer(players[e.Player].mo);if(u==null)return;
        if(e.Name=="house_start"){
            SETUP
            Mid=Hinge+32*Dir;Inward=(-Dir.Y,Dir.X,0);
            double angle=VectorAngle(Inward.X,Inward.Y);
            u.bInvulnerable=true;u.SetOrigin(Mid-48*Inward,false);u.Angle=angle;u.Pitch=0;u.Vel=(0,0,0);
            Check(Trace(u,Mid-34*Inward+(0,0,60),angle,0,70),"closed door");
            Check(!Trace(u,Window-28*Inside+(0,0,92),VectorAngle(Inside.X,Inside.Y),0,64),"window sight line");
            Check(Trace(u,Window-28*Inside+(0,0,30),VectorAngle(Inside.X,Inside.Y),0,64),"solid sill");
            vector3 room=Mid+47*Inward;
            Check(Trace(u,room+(0,0,70),0,-90,106),"interior ceiling");
            Check(!Trace(u,room+(0,0,192),0,-90,256),"sky above cover");
            Check(Trace(u,room+(0,0,226),0,90,60),"solid roof from above");
        }
        if(e.Name=="house_open"){
            double angle=VectorAngle(Inward.X,Inward.Y);
            Check(!Trace(u,Mid-32*Inward+(0,0,60),angle,0,64),"opened using street face");
            bool moved=true;
            for(int i=0;i<24;i++)if(!u.TryMove(u.Pos.XY+Inward.XY*4,true)){moved=false;break;}
            Check(moved,"walk across the threshold");
            u.SetOrigin(Mid+56*Inward,false);u.Angle=angle+180;u.Pitch=0;u.Vel=(0,0,0);
        }
        if(e.Name=="house_closed_again"){
            Check(Trace(u,Mid+32*Inward+(0,0,60),VectorAngle(-Inward.X,-Inward.Y),0,64),"reclosed after use");
        }
        if(e.Name=="house_return"){
            Check(!Trace(u,Mid+32*Inward+(0,0,60),VectorAngle(-Inward.X,-Inward.Y),0,64),"opened from interior");
            Console.Printf("HOUSE941 DONE failures=%d",Failures);
        }
        if(e.Name=="house_photo"){
            u.SetOrigin(Mid-Inward*210+Dir*75,false);u.Angle=VectorAngle(Mid.X-u.Pos.X,Mid.Y-u.Pos.Y);u.Pitch=-7;u.Vel=(0,0,0);
        }
    }
}'''


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("game",type=Path);p.add_argument("out",type=Path)
    p.add_argument("--overlay",type=Path,action="append",default=[])
    args=p.parse_args();out=args.out.resolve();out.mkdir(parents=True,exist_ok=True);plans=read(ROOT);results={}
    for sheet,name in ((3,"CABARRAS"),(4,"CABAPLAN"),(15,"CAAT15")):
        found={"doors":[],"windows":[]};geometry(plans[sheet],found)
        # Inspect the nearest window of a house with space on both sides of the entrance.
        best=None
        for h in found["doors"]:
            hx,hy,dx,dy=h
            if not found["windows"]:continue
            win=min(found["windows"],key=lambda v:(v[0]-hx)**2+(v[1]-hy)**2)
            gap=(win[0]-hx)**2+(win[1]-hy)**2
            if 9<gap<225:best=h,win;break
        if best is None:raise ValueError(name)
        (hx,hy,dx,dy),(wx,wy,ix,iy)=best
        source=SCRIPT.replace("SETUP",f"Hinge=({hx*32},{hy*32},0);Dir=({dx},{dy},0);Window=({wx*32},{wy*32},0);Inside=({ix},{iy},0);")
        folder=out/name;folder.mkdir(exist_ok=True);probe=folder/"house.pk3"
        with zipfile.ZipFile(probe,"w") as z:
            z.writestr("ZSCRIPT",'version "4.14.2"\n'+source);z.writestr("MAPINFO",'gameinfo { AddEventHandlers="AtlasHouseProbe" }')
        cmd="wait 120; netevent house_start; wait 8; +use; wait 2; -use; wait 45; netevent house_open; wait 230; netevent house_closed_again; +use; wait 2; -use; wait 45; netevent house_return; netevent house_photo; wait 12; screenshot house.png; wait 8; quit"
        log=run(args.game.resolve(),folder,["+map",name],cmd,[*(a.resolve() for a in args.overlay),probe],timeout=420)
        results[name]=[line for line in log.splitlines() if line.startswith("HOUSE941")]
        (out/"results.json").write_text(json.dumps(results,indent=2)+"\n")
    if not all("HOUSE941 DONE failures=0" in v for v in results.values()):raise SystemExit(1)


if __name__=="__main__":main()
