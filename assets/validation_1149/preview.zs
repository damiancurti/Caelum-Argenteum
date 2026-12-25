class CaelumDailyTest : StaticEventHandler
{
    CaelumCivilian walkers[3];
    Actor presenter;
    void Strollers(CaelumSocialWorld w,CaelumPlayer u,bool single)
    {
        w.Finish();
        w.NextCheck=level.time+CaelumDailyRules.Late;
        w.NextChat=level.time+CaelumDailyRules.Late;
        u.SetOrigin((-252,0,0),false);u.Angle=0;
        for(int i=0;i<3;i++)if(walkers[i]!=null)walkers[i].Destroy();
        for(int i=0;i<(single?1:2);i++)
        {
            vector3 p=(single?-203:-128,210-i*12,0);
            p.X+=i*48;
            let c=w.Person(p,i);
            if(c==null)continue;
            c.Home=p;c.Destination=p-(0,420,0);
            c.Outbound=true;c.Solo=single;
            walkers[i]=c;
        }
        if(!single && walkers[0]!=null && walkers[1]!=null)
        {
            walkers[0].Partner=walkers[1];walkers[1].Partner=walkers[0];
            w.Begin(u,walkers[0],walkers[1],0);
        }
        else if(walkers[0]!=null)w.NextHello=0;
    }
    override void ConsoleProcess(ConsoleEvent e)
    {
        if(e.Name=='life_back' && Menu.GetCurrentMenu()!=null)Menu.GetCurrentMenu().MenuEvent(Menu.MKEY_Back,false);
        if(e.Name=='life_close')while(Menu.GetCurrentMenu()!=null)Menu.GetCurrentMenu().Close();
    }
    override void NetworkProcess(ConsoleEvent e)
    {
        let u=CaelumPlayer(players[0].mo);
        if(u==null)return;
        let hub=CaelumHouseHubEvents(EventHandler.Find("CaelumHouseHubEvents"));
        if(hub==null)return;
        let w=hub.SocialState();
        if(e.Name=="ca_gesture")Console.Printf("DAILY CUE %d page %d",e.Args[0],e.Args[1]);
        if(e.Name=='life_setup')
        {
            u.CharacterCreationComplete=true;u.CreationWizardOpen=false;
            u.bInvulnerable=true;u.bNotarget=true;
            u.CurrentHunger=u.CurrentThirst=u.CurrentSleep=u.CurrentLucidity=100;
            u.PersistCharacterState();
            let hud=CaelumHUDOverlay(EventHandler.Find("CaelumHUDOverlay"));
            if(hud!=null && level.MapName=="MAROOM")hud.HUDFont=null;
            if(level.MapName=="MAROOM")
            {
                u.SetOrigin((-245,0,0),false);u.Angle=0;
                CaelumDiningWorld.Place(105,(0,0,0),2,0);
            }
            if(level.MapName=="MAP03")u.SetOrigin(CaelumBarracasData.HouseRoad(0),false);
            if(level.MapName=="CABAIRES")u.SetOrigin((1408,768,0),false);
            if(level.MapName!="MAROOM")u.Angle=90;
            w.Refresh();
            Console.Printf("DAILY READY %s %d",level.MapName,w.People.Size());
        }
        if(e.Name=="life_reset" || e.Name=="life_joy" || e.Name=="life_clap" || e.Name=="life_slam" || e.Name=="life_kiss" || e.Name=="life_hello" ||
            e.Name=="life_single" || e.Name=="life_walk")
        {
            if(presenter!=null)presenter.Destroy();
            for(int i=0;i<3;i++)if(walkers[i]!=null)walkers[i].Destroy();
            w.Finish();
            u.SetOrigin((-245,0,0),false);u.Angle=0;
        }
        if(e.Name=="life_walk" || e.Name=="life_single")Strollers(w,u,e.Name=="life_single");
        if(e.Name=="life_celebrate")
        {
            if(presenter!=null)presenter.Destroy();
            Strollers(w,u,false);
            if(w.One==null || w.Two==null)return;
            // Separar las siluetas en los dos turnos, también cuando dan la vuelta.
            for(int i=0;i<2;i++)
            {
                let c=walkers[i];
                c.Home=(-128+i*48,165-i*75,0);c.Destination=c.Home-(0,300,0);
                c.SetOrigin(c.Home,false);
            }
            for(int i=0;i<CaelumAuthoredData.DailyGroups;i++)
            {
                int line=CaelumAuthoredData.DailyFirst(i);
                if(CaelumAuthoredData.DailyCount(i)>=2 && CaelumAuthoredData.DailyCue(line)==CaelumGestures.G_JOY &&
                    CaelumAuthoredData.DailyCue(line+1)==CaelumGestures.G_CLAP)
                {w.Group=i;w.Turn=0;w.Say();break;}
            }
        }
        if(e.Name=="life_log" && presenter!=null)
            Console.Printf("PRESENTER %s active %d view %d model %d",presenter.GetClassName(),u.HasActiveConversation(),w.Direct[0]!=null,presenter.RenderHidden);
        if(e.Name=="life_guard" || e.Name=="life_native" || e.Name=="life_vendor")
        {
            w.Finish();
            for(int i=0;i<3;i++)if(walkers[i]!=null)walkers[i].Destroy();
            if(presenter!=null)presenter.Destroy();
            u.SetOrigin((-275,0,0),false);u.Angle=0;
            class<Actor> who=e.Name=="life_guard"?"CaelumPortDefender":e.Name=="life_vendor"?"CaelumCityMerchant":"CaelumRonnie";
            presenter=Actor.Spawn(who,(-195,0,0),NO_REPLACE);
            presenter.Angle=180;
            presenter.bFriendly=true;presenter.bDormant=false;
            if(presenter is "CaelumRonnie")CaelumRonnie(presenter).StoryAnchored=true;
        }
        if(e.Name=="life_direct")
        {
            if(presenter is "CaelumRonnie")
            {
                presenter.target=null;
                Level.ExecuteSpecial(CaelumConstants.GZDOOM_THING_SET_CONVERSATION_SPECIAL,
                    presenter,null,false,0,CaelumConstants.MAIN_M00_RONNIE_CONVERSATION_ID);
                Console.Printf("DAILY NATIVE %d",presenter.StartConversation(u,true,true));
            }
            else w.Interact(u,presenter,CaelumGestures.G_WAVE,false);
        }
        if(e.Name=="life_log")for(int j=0;j<w.People.Size();j++)
        {
            let c=w.People[j];
            if(c!=null)Console.Printf("CIV %d street %d steps %d solo %d remaining %d x %d y %d",j,c.Road,c.WalkTime,c.Solo,int(c.DistanceToDoor()),int(c.Pos.X),int(c.Pos.Y));
        }
        if(e.Name=="life_log")Console.Printf("DAILY STATE %d people %d speaking %d line %d turn %d siege %d",level.time,w.People.Size(),w.Speaker!=null,w.Caption,w.Turn,w.Sheltering);
        if(e.Name=="life_pair")
        {
            w.Finish();w.LookForPair();
            if(level.MapName!="MAROOM" && w.First!=null)u.Angle=u.AngleTo(w.First);
        }
        if(e.Name=="life_siege")CaelumPortSiege.Get().Deploy(true);
        if(w.People.Size()<2)return;
        let a=w.People[0];let b=w.People[1];
        if(e.Name=="life_slam"){w.Begin(u,a,b,1);if(w.One!=null)w.One.Act(CaelumGestures.G_SLAM);}
        if(e.Name=="life_kiss"){w.Finish();a.Visual.Act(CaelumGestures.G_KISS);}
        if(e.Name=="life_joy")a.Visual.Act(CaelumGestures.G_JOY);
        if(e.Name=="life_clap")a.Visual.Act(CaelumGestures.G_CLAP);
        if(e.Name=="life_hello")CaelumSocialWorld.Greet(u,a);
    }
}
