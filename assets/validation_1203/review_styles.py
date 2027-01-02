"""Exercise every facial style and carry a choice through reload with the #1195 fixture."""
from pathlib import Path
import sys
import time
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'assets/validation_1195'))
import review

if __name__ == '__main__':
    source = review.HERE
    work = ROOT / 'build/style1203' / f'profile-{time.time_ns()}'
    work.mkdir(parents=True)
    proof = (source/'proof.zs').read_text('utf8')
    setup = 'profile.Sex=id%2;'
    probe = 'if(e.Args[0]==3)\n        {\n            let v=u.SocialVisual;'
    assert proof.count(setup)==1 and proof.count(probe)==1
    proof = proof.replace(setup, setup + """
        profile.AppearanceRevision=3;
        profile.Face=3;
        profile.HairStyle=2;
        profile.FaceDetail=4;
        profile.EnsureAppearance();
        if(profile.Face!=3 || profile.HairStyle!=2 || profile.FaceDetail!=0)errors++;
        for(int k=0;k<CaelumAppearance.DETAIL_COUNT;k++)
        {
            profile.FaceDetail=k;
            profile.EnsureAppearance();
            let duplicate=CaelumCharacterProfile(new("CaelumCharacterProfile"));
            duplicate.CopyFrom(profile);
            if(duplicate.FaceDetail!=k || duplicate.Face!=3 || duplicate.HairStyle!=2)errors++;
        }
        profile.FaceDetail=1+((id/2+id%2)%4);""").replace(probe,probe+"""
            Console.Printf("STYLE %d",u.CharacterProfile.FaceDetail);""")
    (work/'proof.zs').write_text(proof,encoding='utf8')
    commands = (source/'gestures.cfg').read_text('utf8')
    commands = commands.replace('openmenu CaelumSocialMenu','openmenu CaelumAppearanceMenu')
    (work/'gestures.cfg').write_text(commands,encoding='utf8')
    review.HERE=work
    review.SETTINGS=review.SETTINGS.replace('vid_preferbackend=1','vid_preferbackend=0')
    review.run(Path(sys.argv[1]).resolve(strict=True), Path('C:/Program Files (x86)/GZDoom/gzdoom.exe'))
    result = max((ROOT/'build/social1195').glob('review-*'),key=lambda p:p.name)
    for name in ['gestures','reload']:
        log=(result/(name+'.log')).read_text('utf8',errors='replace')
        assert re.findall(r'^STYLE (\d)',log,re.M)[:2]==['2','2']
    print('Revision 3 migration, five detail values, repeated copy and saved choice passed.')
