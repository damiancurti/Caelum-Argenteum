"""Capture the actual native creator and check its selectable appearances (#1031)."""
import argparse
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "assets/validation_fitting_controls"))
from studio import ENGINE, probe, run_private

SOURCE = '''version "4.14.2"
class CreatorReview : StaticEventHandler
{
    override void ConsoleProcess(ConsoleEvent e)
    {
        if(e.Name=='review_open')
        {
            menuactive=Menu.On;
            Menu.SetMenu('CaelumNewCharacterMenu');
        }
        if(e.Name!='review_view')return;
        let view=CaelumCharacterCreationMenu(Menu.GetCurrentMenu());
        if(view==null){Console.Printf("CREATOR MISSING");return;}
        int id=e.Args[0];
        view.Page=CaelumAppearance.PAGE;
        view.Race=id<2?CaelumConstants.RACE_HUMAN:id<4?CaelumConstants.RACE_CAELITH:
            id<6?CaelumConstants.RACE_GOBLIN:CaelumConstants.RACE_BEAST_MAN;
        view.Sex=id%2;
        view.BeastForm=id<6?0:(id-6)/2;
        view.Face=0;
        view.HairStyle=0;
        view.SkinTone=id%3;
        view.HairColor=id>=6?0:id%6;
        view.AppearanceRow=id>=6?2:1;
        for(int i=0;i<e.Args[1]%8;i++)view.ChangeChoice(1);
        view.AppearanceRow++;
        for(int i=0;i<e.Args[1]/8;i++)view.ChangeChoice(1);
        view.Preview.Rotation=e.Args[2]%8;
        if(view.Preview.Walking!=(e.Args[2]>=8))view.Preview.ToggleWalking();
        Console.Printf("CREATOR %d %d %d %d",id,view.Face,view.HairStyle,e.Args[2]);
    }
}
'''


def capture(game, out):
    out.mkdir(parents=True, exist_ok=True)
    overlay = out / "review.pk3"
    probe(overlay, "CreatorReview", SOURCE)
    cfg = out / "review.cfg"
    views = [(i, (i+4)%8, (i+2)%8, i%3) for i in range(14)]
    views += [(i, 7, 7, angle+8) for i in (0, 5, 6, 13) for angle in range(8)]
    lines = ["wait 30", "event review_open", "wait 10"]
    for i, (identity, face, style, turn) in enumerate(views):
        path = out / f"view{i}.cfg"
        lines.append(f'exec "{path.as_posix()}"')
        (cfg if i == 0 else out / f"view{i-1}.cfg").write_text("; ".join(lines), encoding="ascii")
        lines = [f"event review_view {identity} {face+style*8} {turn}", "wait 8",
                 f"screenshot view{i}.png", "wait 4"]
    path.write_text("; ".join(lines+["quit"]), encoding="ascii")
    ini = out / "creator.ini"
    ini.write_text("[GlobalSettings]\nvid_preferbackend=1\nvid_fullscreen=false\n"
                   "i_pauseinbackground=false\nvid_activeinbackground=true\nsnd_mastervolume=0.05\n")
    log = out / "engine.log"
    args = [str(ENGINE), "-noautoload", "-iwad", str(game), "-file", str(overlay),
            "-config", str(ini), "-shotdir", str(out), "-window", "-width", "1280", "-height", "720",
            "+language", "es", "+logfile", str(log), "+exec", str(cfg)]
    status = run_private(args, out, log, time.monotonic()+180)
    raw = log.read_text("utf8", errors="replace")
    assert status == 0 and "Execution could not continue" not in raw, raw[-1500:]
    for i, fields in enumerate(views):
        assert "CREATOR "+" ".join(map(str, fields)) in raw, fields
        assert (out / f"view{i}.png").is_file(), i
    print(f"Native creator: {len(views)} captures, all 14 bodies, four walks through eight angles")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("out", type=Path)
    options = parser.parse_args()
    capture(options.game.resolve(), options.out.resolve())
