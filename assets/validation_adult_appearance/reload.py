"""Round-trip the live preview character in an isolated GZDoom save directory."""
import argparse
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "assets/validation_fitting_controls"))
from studio import ENGINE, prepare, probe, run_private

SOURCE = '''version "4.14.2"
class SavedAppearanceReview : EventHandler
{
    CaelumCharacterProfile Recorded;
    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name=='appearance_record')
        {
            Recorded=new("CaelumCharacterProfile");
            Recorded.CopyFrom(CaelumPlayer(players[0].mo).CharacterProfile);
        }
        if(e.Name=='appearance_check' && Recorded!=null)
        {
            Recorded.EnsureAppearance();
            Console.Printf("SAVED LOOK %d %d %d %d %d %d",Recorded.AppearanceRevision,
                CaelumAppearance.Identity(Recorded.Race,Recorded.Sex,Recorded.BeastForm),
                Recorded.SkinTone,Recorded.Face,Recorded.HairStyle,Recorded.HairColor);
        }
    }
}
'''


def check(game, out):
    gallery, _ = prepare(game, out)
    observer = out / "saved.pk3"
    probe(observer, "SavedAppearanceReview", SOURCE)
    ini = out / "isolated.ini"
    ini.write_text("[GlobalSettings]\nvid_preferbackend=1\nvid_fullscreen=false\n"
                   "i_pauseinbackground=false\nvid_activeinbackground=true\nsnd_mastervolume=0.05\n")
    setup = ["wait 80", "netevent outfit_still", "netevent outfit_portrait",
             "netevent outfit_select 13 0 1", "netevent outfit_skin", "netevent outfit_skin",
             "wait 8"] + ["netevent outfit_face", "netevent outfit_hair", "wait 3"] * 7
    for phase in ("save", "reload"):
        log = out / (phase+".log")
        cfg = out / (phase+".cfg")
        if phase == "save":
            mode = ["+map", "VESTIDOR"]
            commands = setup + ["wait 8", "netevent appearance_record", "wait 8",
                                "netevent appearance_check", "wait 4", "save adult1031", "wait 30"]
        else:
            mode = ["-loadgame", next(out.glob("adult1031.zds")).name]
            commands = ["wait 70", "netevent appearance_check", "wait 10"]
        cfg.write_text("; ".join(commands+["quit"]), encoding="ascii")
        args = [str(ENGINE), "-noautoload", "-iwad", str(game), "-file", str(gallery), str(observer),
                "-config", str(ini), "-savedir", str(out), "-window", "+logfile", str(log),
                *mode, "+exec", str(cfg)]
        status = run_private(args, out, log, time.monotonic()+120)
        raw = log.read_text("utf8", errors="replace")
        assert status == 0 and "SAVED LOOK 3 13 2 7 7 0" in raw, raw[-1200:]
        print(phase, "jaguar, second body, tone 3, face 8, coat 8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("out", type=Path)
    options = parser.parse_args()
    check(options.game.resolve(), options.out.resolve())
