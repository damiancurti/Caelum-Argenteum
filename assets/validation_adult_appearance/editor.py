"""Check the actual fitting-room editor, including cancel and confirmation."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "assets/validation_fitting_controls"))
from studio import prepare, probe, run

SOURCE = '''version "4.14.2"
class EditorReview : StaticEventHandler
{
    override void ConsoleProcess(ConsoleEvent e)
    {
        if(e.Name!='review_apply')return;
        let view=CaelumAppearanceMenu(Menu.GetCurrentMenu());
        if(view==null)return;
        view.AppearanceRow=2;view.ChangeChoice(-1);
        view.AppearanceRow=3;view.ChangeChoice(-1);
        view.MenuEvent(e.Args[0]==0?Menu.MKEY_Back:Menu.MKEY_Enter,false);
    }
    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name!='review_report')return;
        let p=CaelumPlayer(players[0].mo).CharacterProfile;
        Console.Printf("EDIT RESULT %d %d %d %d",p.BeastForm,p.Face,p.HairStyle,p.AppearanceEditSerial);
    }
}
'''


def check(game, out):
    gallery, _ = prepare(game, out)
    observer = out / "editor.pk3"
    probe(observer, "EditorReview", SOURCE)
    events = [["netevent outfit_still", "netevent outfit_portrait", "netevent outfit_select 13 0 1", "wait 18"]]
    for i in (0, 1):
        events += [["event outfit_creator", "wait 10", f"screenshot editor{i}.png", "wait 5"],
                   [f"event review_apply {i}", "wait 15", "netevent review_report", "wait 10"]]
    log = run(game, out, gallery, [observer], events, seconds=90)
    for result in ("EDIT RESULT 3 0 0 0", "EDIT RESULT 3 7 7 1"):
        assert result in log, log[-1500:]
    print("F10 cancels without changes and applies face and fur once")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("out", type=Path)
    opts = parser.parse_args()
    check(opts.game.resolve(), opts.out.resolve())
