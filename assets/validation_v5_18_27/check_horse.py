"""Check the parked production horse, boarding and reload in muted native GZDoom."""
import argparse
import json
from pathlib import Path
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'assets/validation_v5_18_22'))
from run_layouts import run

SCRIPT='''class HorseTravelReview : StaticEventHandler {
    override void NetworkProcess(ConsoleEvent e) {
        if(e.Name!="horse_board")return;
        let user=CaelumPlayer(players[e.Player].mo);
        let it=ThinkerIterator.Create("CaelumRidingHorse");
        let horse=CaelumRidingHorse(it.Next());
        if(horse==null || user==null)return;
        user.SetOrigin(horse.BoardingPoint,false);
        user.angle=user.AngleTo(horse);
        bool boarded=horse.Board(user);
        let session=CaelumTransportSession.Find(user);
        bool opened=boarded && session!=null && session.Open && session.Source==horse;
        Console.Printf("HORSE948 %s count=%d parts=%d boarded=%d scale=%.2f",
            level.MapName,it.Next()==null?1:2, int(horse.Parts[0]!=null)+int(horse.Parts[1]!=null),opened,horse.Scale.X);
        if(session!=null)session.Open=false;
    }
}'''

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('game',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--previous',type=Path,help='Produce the save in this earlier standalone version')
    args=parser.parse_args()
    folder=args.output.resolve()
    folder.mkdir(parents=True,exist_ok=True)
    probe=folder/'boarding.pk3'
    with zipfile.ZipFile(probe,'w') as z:
        z.writestr(zipfile.ZipInfo('ZSCRIPT'),'version "4.14.2"\n'+SCRIPT)
        z.writestr(zipfile.ZipInfo('MAPINFO'),'gameinfo {AddEventHandlers="HorseTravelReview"}')
    expected='HORSE948 MAP03 count=1 parts=2 boarded=1 scale=0.40'
    game=args.game.resolve()
    origin=args.previous.resolve() if args.previous else game
    fresh=run(origin,folder,['+map','MAP03'],'wait 100; netevent horse_board; wait 8; save horse948; wait 35; quit',[probe])
    assert expected in fresh and (folder/'horse948.zds').is_file(),fresh[-2000:]
    reload=run(game,folder,['-loadgame','horse948.zds'],'wait 60; netevent horse_board; wait 8; screenshot boarding.png; wait 8; quit',[probe])
    assert expected in reload,reload[-2000:]
    result={'source':origin.parent.name,'destination':game.parent.name,'new_game':expected,'reload':expected}
    (folder/'horse.json').write_text(json.dumps(result,indent=2)+'\n','utf8')
    print(json.dumps(result))

if __name__=='__main__':
    main()
