"""Exercise native wildlife movement, neutrality, hub persistence and an original atlas save."""
import argparse
import json
from pathlib import Path
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/"assets/validation_v5_18_22"),str(ROOT/"assets/validation_v5_18_25")]
from atlas_save_compat import overlay_for
from check_plantings import probe as plant_probe
from run_layouts import run

SCRIPT='''class CaelumWildlifeInspection : StaticEventHandler {
    override void NetworkProcess(ConsoleEvent e) {
        if(e.Name!="fauna_inspect")return;
        let it=ThinkerIterator.Create("CaelumAtlasWildlife");CaelumAtlasWildlife a;
        int total=0,moved=0,errors=0;let site=CaelumAtlasSite.Journal();
        while((a=CaelumAtlasWildlife(it.Next()))!=null) {
            total++;double d=(a.Pos.XY-a.Home).Length();if(d>1)moved++;
            if(a.Target!=null || a.bSolid || a.bCountKill || a.bShootable || a.bIsMonster || d>a.RangeFromHome()+1)errors++;
        }
        Console.Printf("FAUNA943 %s count=%d moved=%d errors=%d revision=%d",level.MapName,total,moved,errors,site==null?-1:site.WildlifeRevision);
    }
}'''


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("game",type=Path);p.add_argument("out",type=Path);p.add_argument("--legacy-save",type=Path)
    p.add_argument("--legacy-only",action="store_true")
    a=p.parse_args();game=a.game.resolve();out=a.out.resolve();out.mkdir(exist_ok=True,parents=True)
    qa=out/"wildlife.pk3";plant=out/"plants.pk3";plant_probe(plant,(7,24,53,79))
    with zipfile.ZipFile(qa,"w") as z:
        z.writestr("ZSCRIPT",'version "4.14.2"\n'+SCRIPT+"\n"+(Path(__file__).parent/"review.zs").read_text("utf8"))
        z.writestr("MAPINFO",'gameinfo { AddEventHandlers="CaelumWildlifeInspection","CaelumHabitatReview" }')
    cases={}
    def record(label,entry,commands,extras=()):
        text=run(game,out/label,entry,commands,[qa,plant,*extras],timeout=420)
        lines=[l for l in text.splitlines() if l.startswith(("FAUNA943","FLORA942"))]
        cases[label]=lines
        (out/"evidence.json").write_text(json.dumps(cases,indent=2)+"\n")
        if not lines or any("errors=0" not in l for l in lines):raise RuntimeError(f"{label}: {lines}")
        return lines
    def check(label,lines,expected):
        wild=[l for l in lines if l.startswith("FAUNA943")]
        if len(wild)!=len(expected) or any(f"count={count} " not in line or "revision=1" not in line or (count and "moved=0 " in line) for count,line in zip(expected,wild)):
            raise RuntimeError(f"{label}: {wild}")
    checks="wait 195; netevent fauna_inspect; netevent plant_inspect; wait 5"
    for name,sheet in (("capybara",24),("rhea",7),("guanaco",53),("moon",79)):
        if a.legacy_only:continue
        cmd=checks+("; netevent review_wild; wait 12; screenshot wildlife.png; wait 5" if sheet!=79 else "")+"; quit"
        lines=record(name,["+map",f"CAAT{sheet:02d}"],cmd)
        check(name,lines,[0 if sheet==79 else 6])
    if a.legacy_save:
        import shutil
        slot=a.legacy_save.resolve()
        compat=overlay_for(slot,game,out/"compat")
        if not compat:raise RuntimeError("Expected the original visited atlas geometry")
        folder=out/"migrate";folder.mkdir(exist_ok=True);shutil.copyfile(slot,folder/"old.zds")
        lines=record("migrate",["-loadgame","old.zds"],checks+"; changemap CAAT07; "+checks+"; changemap CAAT24; "+checks+"; save updated; wait 40; quit",[compat])
        check("migrate",lines,[6,6,6])
        folder=out/"reload";folder.mkdir(exist_ok=True);shutil.copyfile(out/"migrate/updated.zds",folder/"updated.zds")
        lines=record("reload",["-loadgame","updated.zds"],checks+"; quit",[compat])
        check("reload",lines,[6])


if __name__=="__main__":main()
