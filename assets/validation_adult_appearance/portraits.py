"""Exercise the actual portrait controls and saved look migration on a private map."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "assets/validation_fitting_controls"))
from studio import prepare, probe, run

SOURCE = '''version "4.14.2"
class ProfileReview : StaticEventHandler
{
    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name!='profile_review')return;
        let old=new("CaelumCharacterProfile");
        let copy=new("CaelumCharacterProfile");
        int checked=0;
        for(int id=0;id<14;id++)
        {
            old.Race=id<2?CaelumConstants.RACE_HUMAN:id<4?CaelumConstants.RACE_CAELITH:
                id<6?CaelumConstants.RACE_GOBLIN:CaelumConstants.RACE_BEAST_MAN;
            old.Sex=id%2;
            old.AppearanceRevision=2;
            old.BeastForm=id<6?0:(id-6)/2;
            old.SkinTone=2;old.Face=3;old.HairStyle=2;old.HairColor=4;
            copy.CopyFrom(old);
            if(copy.Face!=(id<6?3:0) || copy.HairStyle!=(id<6?2:0) || copy.HairColor!=(id<6?4:0)
                || copy.SkinTone!=2 || copy.BeastForm!=old.BeastForm || copy.AppearanceRevision!=3)
                return;
            old.AppearanceRevision=3;
            for(int tone=0;tone<3;tone++)
            for(int face=0;face<8;face++)
            for(int hair=0;hair<8;hair++)
            for(int color=0;color<(id<6?6:1);color++)
            {
                old.SkinTone=tone;old.Face=face;old.HairStyle=hair;old.HairColor=color;
                copy.CopyFrom(old);
                copy.EnsureAppearance();
                int packed=CaelumAppearance.Pack(copy.BeastForm,copy.Face,copy.HairStyle,copy.HairColor);
                if(!CaelumAppearance.ValidPacked(copy.SkinTone,packed) || packed%4!=old.BeastForm
                    || packed/4%8!=face || packed/32%8!=hair || packed/256!=color
                    || CaelumAppearance.HeadSprite(id,tone,face)<0
                    || (CaelumAppearance.HairSprite(id,tone,hair,color)>=0)!=(id<6 || hair>0))
                    return;
                checked++;
            }
        }
        Console.Printf("PROFILE REVIEW %d",checked);
    }
}
'''


def capture(game, out):
    gallery, _ = prepare(game, out)
    check = out / "profiles.pk3"
    probe(check, "ProfileReview", SOURCE)
    events = [["netevent outfit_still", "netevent outfit_hud 0", "netevent outfit_portrait",
               "netevent profile_review", "wait 16"]]
    for form in range(14):
        events.append([f"netevent outfit_select {form} 0 1", "netevent outfit_angle 1", "wait 5"])
        for option in range(8):
            events.append(["wait 8", f"screenshot p{form}-{option}.png", "wait 3",
                           "netevent outfit_face", "netevent outfit_hair"])
    log = run(game, out, gallery, [check], events, seconds=300)
    assert "PROFILE REVIEW 8448" in log
    for form in range(14):
        for option in range(8):
            assert f"PORTRAIT form={form} face={option} tone=0 turn=1" in log
            assert f"HAIR form={form} style={option} color={int(form<6)} turn=1" in log
            assert (out / f"p{form}-{option}.png").is_file()
    print("Native profile migration, 8448 saved choices and 112 head views")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("out", type=Path)
    options = parser.parse_args()
    capture(options.game.resolve(), options.out.resolve())
