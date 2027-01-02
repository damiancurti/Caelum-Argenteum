// Sólo para partidas desechables. Nunca se empaqueta en el juego.
// La prueba posiciona al viajero y simula daños, rescates y resultados del asedio.
class CaelumChapterProof : EventHandler
{
    int last;
    override void WorldTick()
    {
        let user=CaelumPlayer(players[0].mo);
        let c=CaelumChapter.Read(user);
        if(c==null)return;
        if(c.Step==last && level.time%TICRATE!=0)return;
        last=c.Step;
        let r=user.GetPersistentCharacterState(false);
        let w=CaelumMainM00QuestController(EventHandler.Find("CaelumMainM00QuestController"));
        Console.Printf("P1170 %s t=%d step=%d p=%d score=%d xyz=%.0f,%.0f,%.0f hp=%d sword=%d q=%d key=%d box=%d deck=%d doorway=%d",level.MapName,level.time,c.Step,c.Page,c.Correct,user.Pos.X,user.Pos.Y,user.Pos.Z,user.health,c.SwordId,r==null?-1:r.QuestStage[0],user.FindInventory("CaelumSilverKey")!=null,CaelumMainM00FoolCapture.HasOwnedBox(user),CaelumTarotDeckRules.InOwnedBox(user),CaelumMainM00Return.IsReady(user));
        if(w!=null && w.ChapterSet!=null && w.ChapterSet.Invader!=null)
        {
            let v=w.ChapterSet.Invader;
            Console.Printf("BEAST %.0f,%.0f,%.0f hp=%d player=%d invis=%d",v.Pos.X,v.Pos.Y,v.Pos.Z,v.health,v.target==user,v.bInvisible);
        }
    }
    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name!="probe")return;
        let user=CaelumPlayer(players[0].mo);
        let c=CaelumChapter.Read(user);
        let w=CaelumMainM00QuestController(EventHandler.Find("CaelumMainM00QuestController"));
        if(user==null || c==null || w==null || w.ChapterSet==null)return;
        let r=user.GetPersistentCharacterState(false);
        if(e.Args[0]==16 && level.MapName=="MAP02")
        {
            int found=0,models=0;
            let it=ThinkerIterator.Create("CaelumAnchoredResident");CaelumAnchoredResident body;
            while((body=CaelumAnchoredResident(it.Next()))!=null)
            {
                if(!body.IsEscortPrisoner())continue;
                int id=body.EscortPrisonerId;
                found|=1<<id;
                if(body.bInvisible)models|=1<<id;
                if((e.Args[1]&(1<<id))==0)continue;
                body.ReleaseEscortPrisoner(user);
                Console.Printf("RELEASE id=%d state=%d",id,user.GetPrisonerRescueState(id));
                body.MarkEscortPrisonerExtracted(user);
            }
            Console.Printf("CELLS mask=%d models=%d save=%d%d%d%d aceAvailable=%d",found,models,user.GetPrisonerRescueState(0),user.GetPrisonerRescueState(1),user.GetPrisonerRescueState(2),user.GetPrisonerRescueState(3),CaelumArcanaProgress.CanCapture(r,CaelumConstants.TAROT_CUPS_ACE));
        }
        if(e.Args[0]==17 && level.MapName=="MAP02")
        {
            let beast=w.ChapterSet.Invader;
            if(beast!=null)
            {
                beast.Woken=true;
                beast.bShootable=true;
                beast.DamageMobj(user,user,1000000,'Melee',DMG_FORCED);
                Console.Printf("REMATCH hp=%d slain=%d leave=%d",beast.health,c.MinotaurKilled,CaelumSewerMaze.CanLeave(user));
            }
        }
        if(e.Args[0]==18)
        {
            Console.Printf("OUTCOME %s save=%d%d%d%d complete=%d later=%d",level.MapName,user.GetPrisonerRescueState(0),user.GetPrisonerRescueState(1),user.GetPrisonerRescueState(2),user.GetPrisonerRescueState(3),c.Completed,c.Returned);
        }
        if(e.Args[0]==19)
        {
            c.Change(user,CaelumChapterData.RUINS);c.InRuins=true;
            c.TravelTo(user,"CALANUS");
        }
        if(e.Args[0]==21 && level.MapName=="MAP03" && c.Welcomed)
        {
            Console.Printf("GUEST home=%d owner=%d",CaelumChapter.Guest(user,c.GuestHouse),r.HouseRestitutionConfirmed);
            c.TravelTo(user,CaelumHouseHubData.MapName(c.GuestHouse));
        }
        if(e.Args[0]==22 && CaelumHouseHubData.HouseForMap(level.MapName)==c.GuestHouse)
        {
            let host=w.ChapterSet.Captain;
            Console.Printf("HOME guest=%d allowed=%d captain=%d owner=%d",CaelumChapter.Guest(user,c.GuestHouse),CaelumPropertyRules.ResidenceAllowed(user),host!=null,r.HouseRestitutionConfirmed);
            if(host!=null)CaelumChapter.Move(user,host.Pos-(100,0,0),0);
        }
        if(e.Args[0]==23)c.TravelTo(user,"MAP03");
        if(e.Args[0]==24 && level.MapName=="MAP03")
        {
            let p=CaelumPortSiege.Get();
            if(p==null)return;
            bool started=p.SiegeStarted;
            let director=p.Director;
            p.Director=new("CaelumBattleDirector");
            p.Director.Defeated=true;
            p.SiegeStarted=true;
            c.Welcomed=false;
            w.ChapterSet.Port(c,user);
            Console.Printf("LATE battle=%d step=%d guest=%d victory=%d",c.SawBattle,c.Step,CaelumChapter.Guest(user,c.GuestHouse),p.Victory);
            p.Director=director;
            p.SiegeStarted=started;
            bool won=p.Victory;
            p.Victory=true;
            w.ChapterSet.Port(c,user);
            c.Answer(user,CaelumChapterData.VICTORY,0,2);
            w.ChapterSet.Port(c,user);
            Console.Printf("DEFER later=%d complete=%d step=%d",c.Returned,c.Completed,c.Step);
            p.Victory=won;
        }
        if(e.Args[0]==15)
        {
            let port=CaelumPortSiege(Actor.Spawn("CaelumPortSiege",user.Pos+(0,0,512),NO_REPLACE));
            port.ChapterSiege=true;
            let boss=CaelumPortCommander(Actor.Spawn("CaelumPortCommander",user.Pos+(0,0,512),NO_REPLACE));
            boss.bBuddha=true;
            let enemy=CaelumMandinga(Actor.Spawn("CaelumMandinga",user.Pos+(0,0,512),NO_REPLACE));
            port.Boss=port.RegisterAttacker(boss);
            let other=port.RegisterAttacker(enemy);
            let gate=CaelumSiegeRouteNode(Actor.Spawn("CaelumSiegeRouteNode",boss.Pos,NO_REPLACE));
            gate.IsExit=true;
            port.Boss.ExitNode=gate;
            for(int i=0;i<12;i++)
            {
                let ram=CaelumBatteringRam(Actor.Spawn("CaelumBatteringRam",user.Pos+(0,0,512),NO_REPLACE));
                port.RegisterMachine(ram);ram.Captured=i!=11;
            }
            port.SealRoster();
            port.Reinforcements=new("CaelumSiegeReinforcements");
            port.Reinforcements.Enabled=true;
            boss.health=1;
            port.CheckChapterArmy();
            bool engines=boss.ShouldRetreat();
            port.Machines[11].Captured=true;
            port.CheckChapterArmy();
            bool soldiers=boss.ShouldRetreat();
            other.ConfirmedDead=true;enemy.health=0;
            port.Reinforcements.Remaining=1;
            port.CheckChapterArmy();
            bool reserve=boss.ShouldRetreat();
            port.Reinforcements.Remaining=0;
            port.Reinforcements.Pending=1;
            port.CheckChapterArmy();
            bool pending=boss.ShouldRetreat();
            port.Reinforcements.Pending=0;
            port.ResolveVictory(true);
            bool flee=boss.ShouldRetreat();
            bool early=port.Victory;
            port.ConfirmBossRetreat(port.Boss);
            port.ResolveVictory(true);
            port.ResolveVictory(true);
            Console.Printf("SIEGE engine=%d soldiers=%d reserve=%d pending=%d flee=%d early=%d won=%d count=%d alive=%d",engines,soldiers,reserve,pending,flee,early,port.Victory,port.VictoryCount,boss.health);
            for(int i=0;i<port.Machines.Size();i++)port.Machines[i].Destroy();
            boss.Destroy();enemy.Destroy();gate.Destroy();port.Destroy();
        }
        if(e.Args[0]==1 && w.ChapterSet.Invader!=null)
        {
            let attacker=w.ChapterSet.Invader;
            user.DamageMobj(attacker,attacker,10,'Melee');
        }
        if(e.Args[0]==2)
        {
            for(int i=0;i<4;i++)
            {
                let a=w.StoryResidents[i];if(a!=null)Console.Printf("PERSON %d %s %.1f %.1f %.1f",i,a.GetClassName(),a.Pos.X,a.Pos.Y,a.Pos.Z);
            }
            let keeper=w.StoryResidents[3];
            if(keeper!=null)
            {
                CaelumChapter.Move(user,keeper.Pos+(0,-80,0),90);
                Console.Printf("GUIDE %d",c.Guide(user,keeper));
            }
        }
        if(e.Args[0]==3)CaelumChapter.Move(user,(-1950,0,0),180);
        if(e.Args[0]==4 && w.TrialBull!=null)
        {
            w.TrialBull.DamageMobj(user,user,1000000,'Melee',DMG_FORCED);
        }
        if(e.Args[0]==5 && w.FoolEssence!=null)
        {
            let essence=w.FoolEssence;
            CaelumChapter.Move(user,essence.Pos+(64,0,0),180);
            Console.Printf("ESSENCE usable=%d ready=%d box=%d",essence.IsAvailable(user),CaelumMainM00FoolCapture.CanApproach(user,essence),r.MagicBoxItemId);
        }
        if(e.Args[0]==6 && w.FoolEssence!=null)
        {
            let essence=w.FoolEssence;
            let image=CaelumM00FoolCaptureImage(Actor.Spawn("CaelumM00FoolCaptureImage",essence.Pos,NO_REPLACE));
            essence.CaptureUser=user;
            essence.CaptureImage=image;
            essence.CaptureTics=0;
            essence.CaptureBoxId=r.MagicBoxItemId;
            image.Anchor=essence;
            image.sprite=Actor.GetSpriteIndex(CaelumTarotArt.FrontSprite(essence.CardId()));
            Console.Printf("CAPTURE in progress %d",essence.CaptureBoxId);
        }
        if(e.Args[0]==7 && w.ReturnDoor!=null)
        {
            CaelumChapter.Move(user,w.ReturnDoor.Pos+(60,0,0),180);
            Console.Printf("DOOR %d",w.ReturnDoor.Used(user));
        }
        if(e.Args[0]==9 && level.MapName=="MAP02")
        {
            Console.Printf("SEWER exit=%d ace=%d zupay=%d optional=%d",CaelumSewerMaze.CanLeave(user),r.HasTarotCard(CaelumConstants.TAROT_CUPS_ACE),r.SewerZupayDefeated,c.MinotaurKilled);
            c.TravelTo(user,"MAP03");
        }
        if(e.Args[0]==10 && level.MapName=="MAP03")
        {
            Console.Printf("CITY stay=%d prior=%d",CaelumChapter.Guest(user,c.GuestHouse),r.HouseRestitutionConfirmed);
            c.Change(user,CaelumChapterData.VICTORY);
        }
        if(e.Args[0]==11 && level.MapName=="CALANUS")CaelumChapter.Move(user,CaelumChapterData.Foyer()-(user.UseRange/2,0,0),0);
        if(e.Args[0]==8)
        {
            Console.Printf("PASS canLeave=%d ace=%d zupay=%d",CaelumSewerMaze.CanLeave(user),r.HasTarotCard(CaelumConstants.TAROT_CUPS_ACE),r.SewerZupayDefeated);
        }
    }
}
