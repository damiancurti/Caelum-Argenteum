"""Reload a private older MAP01 save and inspect its four real residents in place."""
from pathlib import Path
import argparse
import os
import subprocess
import sys
import time
import zipfile

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from assets.validation_1117.terminal import ENGINE

# Each authoring probe is one explicit typed query, never a per-tic scan.
ROOM="""
version "4.14.2"
class CACastVisit : EventHandler
{
    Actor lens;
    int savedAt;
    override void ConsoleProcess(ConsoleEvent e)
    {
        if(e.Name=='visit_close')while(Menu.GetCurrentMenu()!=null)Menu.GetCurrentMenu().Close();
    }
    override void WorldLoaded(WorldEvent e)
    {
        Console.Printf("VISIT LOAD %s save=%d",level.MapName,int(e.IsSaveGame));
    }
    override void NetworkProcess(ConsoleEvent e)
    {
        let user=CaelumPlayer(players[0].mo);
        if(user==null)return;
        if(e.Name=='visit_setup')
        {
            user.CharacterCreationComplete=true;
            user.CreationWizardOpen=false;
            user.bInvulnerable=true;
            user.PersistCharacterState();
            savedAt=level.maptime;
            Console.Printf("VISIT SETUP %d",savedAt);
        }
        if(e.Name!='visit_actor')return;
        if(lens==null)Console.Printf("VISIT STAMP %s %d",level.MapName,savedAt);
        static const Class<Actor> subjects[]={'CaelumRulo','CaelumCaella','CaelumArgento','CaelumRonnie'};
        int i=e.Args[0];
        let it=ThinkerIterator.Create(subjects[i]);
        let a=CaelumAnchoredResident(it.Next());
        if(a==null){Console.Printf("VISIT MISSING %d",i);return;}
        let hud=CaelumHUDOverlay(EventHandler.Find("CaelumHUDOverlay"));
        if(hud!=null)hud.HUDFont=null;
        if(lens==null)lens=Actor.Spawn("MapSpot",user.Pos,NO_REPLACE);
        lens.bNoGravity=true;
        double d=a.Height*1.03;
        double ang=a.Angle+e.Args[1];
        lens.SetOrigin(a.Pos+(d*cos(ang),d*sin(ang),a.Height*.54),false);
        lens.Angle=ang+180;
        user.player.camera=lens;
        Console.Printf("VISIT RESIDENT %d %s anchored=%d",i,a.GetClassName(),int(a.IsProtectedStoryResident()));
    }
}
"""


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--old",type=Path,required=True)
    cli.add_argument("--game",type=Path,required=True)
    cli.add_argument("--engine",type=Path,default=ENGINE)
    args=cli.parse_args()
    base=ROOT/"build"/"1121-mansion"/str(time.time_ns())
    base.mkdir(parents=True)
    print(base,flush=True)
    with zipfile.ZipFile(base/"visit.pk3","w") as z:
        z.writestr("ZSCRIPT",ROOM)
        z.writestr("MAPINFO",'gameinfo { AddEventHandlers="CACastVisit" }\n')
    for side,package in [("before",args.old),("after",args.game)]:
        out=base/side
        out.mkdir()
        (out/"session.ini").write_text("""[GlobalSettings]
vid_fullscreen=false
vid_preferbackend=1
vid_activeinbackground=true
i_pauseinbackground=false
vid_lowerinbackground=false
i_soundinbackground=true
snd_mastervolume=0.05
snd_musicvolume=0
vid_maxfps=60
language=es
show_messages=false
""")
        cfg=["wait 135","event visit_close","r_drawplayersprites 0","show_messages 0","crosshair 0"]
        if side=="before":
            load=["+map","MAP01"]
            cfg+=["netevent visit_setup","wait 10","event visit_close","save cast1121","wait 12"]
        else:
            saved=(base/"before"/"cast1121.zds").resolve(strict=True)
            (out/saved.name).write_bytes(saved.read_bytes())
            load=["-loadgame",saved.name]
        for i in range(4):
            for angle in (0,45):
                cfg+=[f"netevent visit_actor {i} {angle}","wait 10",f"screenshot npc{i}_{angle}.png","wait 5"]
        cfg+=["wait 5","quit"]
        (out/"start.cfg").write_text("; ".join(cfg)+"\n")
        cmd=[str(args.engine.resolve(strict=True)),"-noautoload","-iwad",str(package.resolve(strict=True)),
             "-file",str(base/"visit.pk3"),"-config",str(out/"session.ini"),"-savedir",str(out),
             "-window","-width","1280","-height","720","+logfile",str(out/"engine.log"),
             *load,"+exec",str(out/"start.cfg")]
        startup=subprocess.STARTUPINFO()
        startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow=4
        with (out/"output.log").open("wb") as log:
            p=subprocess.Popen(cmd,cwd=out,stdout=log,stderr=subprocess.STDOUT,startupinfo=startup,
                               env=dict(os.environ,ALSOFT_DRIVERS="null"))
            print(side,p.pid,flush=True)
            try:code=p.wait(timeout=105)
            except subprocess.TimeoutExpired:
                p.terminate()
                raise
        text=(out/"engine.log").read_text(encoding="utf8",errors="replace")
        print([line for line in text.splitlines() if "VISIT" in line],flush=True)
        assert not code and text.count("anchored=1")==8 and len(list(out.glob("npc*.png")))==8
        # Local handlers are deserialized on load. Verify their stored
        # pre-save tick rather than relying on a second WorldLoaded event.
        if side=="before":
            stamp=next(row.split()[-1] for row in text.splitlines() if "VISIT SETUP " in row)
            assert int(stamp)>0
        else:
            assert "VISIT SETUP " not in text and f"VISIT STAMP MAP01 {stamp}" in text


if __name__=="__main__":
    main()
