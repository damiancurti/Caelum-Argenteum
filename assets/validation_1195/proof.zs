// Assisted checks run only on the disposable player profile.
class CaelumChapterProof : EventHandler
{
    int checks,errors,bodies;
    Actor witness;
    CaelumRestChair seat;
    CaelumDiningTable table;

    void SelectBody(CaelumPlayer u,int id)
    {
        let c=CaelumChapter.Read(u);
        CaelumPlayableSocial.Request(u,0);
        u.VisualPipeUntil=0;
        c.Completed=true;
        c.Change(u,id==14?CaelumChapterData.PRACTICE:CaelumChapterData.FINISHED);
        if(id==14)return;
        let profile=u.CharacterProfile;
        profile.Race=id<2?CaelumConstants.RACE_HUMAN:id<4?CaelumConstants.RACE_CAELITH:
            id<6?CaelumConstants.RACE_GOBLIN:CaelumConstants.RACE_BEAST_MAN;
        profile.Sex=id%2;
        profile.BeastForm=id<6?0:(id-6)/2;
    }
    void Verify(CaelumPlayer u,int id,bool sit)
    {
        let rest=CaelumRestState.Get(u,true);
        if(sit)
        {
            if(seat==null)seat=CaelumRestChair(Actor.Spawn("CaelumRestChair",u.Pos,NO_REPLACE));
            if(table==null)table=CaelumDiningTable(Actor.Spawn("CaelumDiningTableSmall",u.Pos+(u.UseRange,0,0),NO_REPLACE));
            rest.Furniture=seat;seat.Occupant=u;rest.UsesFurniture=true;
            rest.Status=CaelumRestRules.STATUS_ACTIVE;rest.Mode=CaelumRestRules.MODE_WAIT;rest.OriginMap=level.MapName;
        }
        int before=errors;
        int armor[4];
        int weapon=u.ActiveWeaponItemId,shield=u.EquippedShieldItemId;
        for(int slot=0;slot<4;slot++)armor[slot]=u.EquippedArmorItemId[slot];
        for(int n=1;n<CaelumGestures.Count+2;n++)
        {
            // Check both responses with arms already folded.
            // Each base gesture starts at rest. A slam requires a table.
            CaelumPlayableSocial.Request(u,0);
            if(n==CaelumGestures.G_SLAM && !sit)
            {
                CaelumPlayableSocial.Request(u,n);checks++;
                if(u.SocialVisual!=null)errors++;
                continue;
            }
            if(n==CaelumGestures.G_SLAM && !CaelumPlayableSocial.AtTable(u))errors++;
            if(n==CaelumGestures.G_SMOKE)u.VisualPipeUntil=level.time+CaelumGestures.Length(n);
            else u.VisualPipeUntil=0;
            if(n>=CaelumGestures.Count)CaelumPlayableSocial.Start(u,CaelumGestures.G_CROSS);
            int request=n<CaelumGestures.Count?n:CaelumGestures.G_YES+n-CaelumGestures.Count;
            if(n==CaelumGestures.G_SLAM)CaelumPlayableSocial.Request(u,request);
            else CaelumPlayableSocial.Start(u,request);
            let v=u.SocialVisual;
            checks++;
            if(v==null || v.Cue!=n || v.PlayerLook!=id || v.Seated!=sit)
            {errors++;Console.Printf("BAD %d %d %d",id,n,sit);continue;}
            int duration=CaelumGestures.Length(n);
            for(int age=0;age<=duration;age+=CaelumGestures.Stride)
            {
                v.Started=level.time-age;v.Present();
                int expected=CaelumGestures.Sample(n,age,sit);
                if(v.LastFrame!=expected || v.frame!=expected%26 || v.sprite!=v.FindStateByString(String.Format("Bank%d",expected/26)).sprite
                    || (v.HiddenVisual.RenderHidden&2)==0 || v.Dealing!=(n==CaelumGestures.G_CARDS)
                    || v.Smoking!=(n==CaelumGestures.G_SMOKE))
                {errors++;Console.Printf("SAMPLE %d %d %d age=%d got=%d want=%d",id,n,sit,age,v.LastFrame,expected);break;}
            }
        }
        u.VisualPipeUntil=0;
        CaelumPlayableSocial.Request(u,0);
        checks++;
        if(u.SocialVisual!=null || (u.RenderHidden&2)!=0)errors++;
        if(sit)
        {
            Console.Printf("TABLE check=%d",CaelumPlayableSocial.AtTable(u));
            rest.Status=CaelumRestRules.STATUS_NONE;rest.Furniture=null;seat.Occupant=null;
            rest.UsesFurniture=false;
        }
        if(weapon!=u.ActiveWeaponItemId || shield!=u.EquippedShieldItemId)errors++;
        for(int slot=0;slot<4;slot++)if(armor[slot]!=u.EquippedArmorItemId[slot])errors++;
        Console.Printf("BODY id=%d seated=%d checks=%d errors=%d",id,sit,checks,errors-before);
    }
    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name!="socialproof")return;
        let u=CaelumPlayer(players[0].mo);
        if(u==null || CaelumChapter.Read(u)==null || (level.MapName!="CAPRE" && e.Args[0]!=3))return;
        int id=e.Args[1];
        if(e.Args[0]==1)SelectBody(u,id);
        if(e.Args[0]==2)
        {
            u.Vel=(0,0,0);
            Verify(u,id,false);Verify(u,id,true);bodies++;
        }
        if(e.Args[0]==3)
        {
            let v=u.SocialVisual;
            Console.Printf("REPORT body=%d cue=%d frame=%d me=%d hidden=%d actor=%d camera=%d",CaelumPlayableSocial.Identity(u),
                v==null?-1:v.Cue,v==null?-1:v.LastFrame,u.player.camera==u,u.RenderHidden,u.VisualActionBank,u.player.camera is "CaelumSocialCamera");
        }
        if(e.Args[0]==4)
            Console.Printf("TOTAL bodies=%d checks=%d errors=%d",bodies,checks,errors);
        if(e.Args[0]==6)
        {
            let guest=Actor.Spawn("CaelumCivilian",u.Pos+(u.UseRange,0,0),NO_REPLACE);
            CaelumSocialWorld.Greet(u,guest);
            bool greeted=u.SocialVisual!=null && u.SocialVisual.Cue==CaelumGestures.G_WAVE;
            guest.Destroy();
            CaelumPlayableSocial.Request(u,0);
            let link=CaelumCardSeat.Get(u);
            link.Solo=CaelumClassicGame.Create();
            link.SoloOpen=true;
            link.Solo.Begin(CaelumClassicGame.CHINCHON);
            link.Solo.Turn=0;
            int rev=link.Solo.Revision;
            bool stale=CaelumClassicAccess.Request(u,CaelumClassicGame.OP_TAKE_STOCK,0,rev+1);
            bool refused=!stale && u.SocialVisual==null;
            bool played=CaelumClassicAccess.Request(u,CaelumClassicGame.OP_TAKE_STOCK,0,rev);
            bool cards=u.SocialVisual!=null && u.SocialVisual.Cue==CaelumGestures.G_CARDS;
            link.SoloOpen=false;
            CaelumPlayableSocial.Request(u,0);
            u.Vel=(1,0,0);
            CaelumPlayableSocial.Start(u,CaelumGestures.G_WAVE);
            bool walking=u.SocialVisual!=null && u.SocialVisual.LastFrame>=CaelumGestures.Half*2+34;
            u.Vel=(0,0,0);
            CaelumPlayableSocial.Request(u,0);
            Console.Printf("LINKS greeted=%d rejected=%d played=%d cards=%d walking=%d",greeted,refused,played,cards,walking);
        }
        if(e.Args[0]==8)
        {
            bool blocked=u.SocialVisual==null;
            witness=Actor.Spawn("CaelumCivilian",u.Pos+(u.UseRange,0,0),NO_REPLACE);
            u.player.ConversationPC=u;
            u.player.ConversationNPC=witness;
            witness.bInConversation=true;
            Console.Printf("DIALOG blocked=%d session=%d",blocked,CaelumSocialization.InConversation(u));
        }
        if(e.Args[0]==9)
        {
            let active=u.SocialVisual;
            Console.Printf("REPLY cue=%d camera=%d",active==null?-1:active.Cue,u.player.camera==u);
            u.player.ConversationPC=null;
            u.player.ConversationNPC=null;
            witness.bInConversation=false;
            witness.Destroy();
            CaelumPlayableSocial.Request(u,0);
        }
        if(e.Args[0]==7)
        {
            let c=CaelumChapter.Read(u);
            c.TravelTo(u,"CALANUS");
        }
        if(e.Args[0]==5)
        {
            let pipe=CaelumSmokingPipe(Actor.Spawn("CaelumSmokingPipe",u.Pos,NO_REPLACE));
            pipe.AttachToOwner(u);
        }
    }
}
