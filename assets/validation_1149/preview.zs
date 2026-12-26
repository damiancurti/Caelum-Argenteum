class CaelumDailyTest : StaticEventHandler
{
    CaelumCivilian walkers[3];
    Actor presenter;
    int PreviewTopic;
    CaelumCityMerchant SampleShop;
    CaelumSocialWorld SampleWorld;
    void ClearGames(CaelumSocialWorld w)
    {
        for(int i=0;i<w.People.Size();i++)
        {
            let c=w.People[i];
            if(c!=null && c.Game!=null){c.Game.Close();c.Game=null;}
        }
    }
    // Estas muestras sólo existen en el paquete privado. No modifican la campaña.
    override void WorldTick()
    {
        let w=SampleWorld;
        if(w==null)return;
        if(w.Speaker==null || CaelumAuthoredData.DailyTopic(w.Group)!=PreviewTopic){SampleWorld=null;return;}
        if(level.time+1>=w.TurnEnd && w.Turn<CaelumAuthoredData.DailyCount(w.Group))w.Say();
        w.Audience[0]=true;
    }
    void Sample(CaelumSocialWorld w,CaelumPlayer u,int topic)
    {
        Strollers(w,u,false);
        if(w.One==null || w.Two==null)return;
        for(int n=0;n<2;n++)
        {
            let c=walkers[n];
            c.Home=(390+n*48,130-n*54,0);c.Destination=c.Home-(0,260,0);
            c.SetOrigin(c.Home,false);
        }
        if(SampleShop==null)
        {
            SampleShop=CaelumCityMerchant(Actor.Spawn("CaelumCityMerchant",(-300,-280,0),NO_REPLACE));
            SampleShop.StockInitialized=true;
            SampleShop.SeedSimple('CaelumFoodRation',CaelumCityData.CONSUMABLE_STOCK);
            SampleShop.SeedSimple('CaelumWaterRation',CaelumCityData.CONSUMABLE_STOCK);
        }
        for(int i=0;i<CaelumAuthoredData.DailyGroups;i++)
        {
            if(CaelumAuthoredData.DailyTopic(i)!=topic)continue;
            w.Group=i;w.Turn=0;w.Merchant=SampleShop;w.Say();
            SampleWorld=w;PreviewTopic=topic;w.Audience[0]=true;
            Console.Printf("SAMPLE %d price %d",topic,w.Quote[0]);
            return;
        }
    }
    void TestContext(CaelumPlayer u,CaelumCivilian a,CaelumCivilian b)
    {
        let ctx=new("CaelumSocialContext");
        let sample=new("CaelumWeatherSample");
        sample.Available=true;sample.PrecipitationMmPerHour=1;sample.AirTemperatureC=3;
        ctx.Weather(sample);
        bool ok=ctx.Allows(CaelumAuthoredData.TOPIC_RAIN) && !ctx.Allows(CaelumAuthoredData.TOPIC_CLEAR);
        sample.AirTemperatureC=-1;ctx.Weather(sample);
        ok=ok && ctx.Allows(CaelumAuthoredData.TOPIC_SNOW) && !ctx.Allows(CaelumAuthoredData.TOPIC_RAIN);
        sample.PrecipitationMmPerHour=0;sample.WindSpeedKmh=10;ctx.Weather(sample);
        ok=ok && ctx.Allows(CaelumAuthoredData.TOPIC_CLEAR) && ctx.Allows(CaelumAuthoredData.TOPIC_WIND);
        sample.CloudFraction=1;ctx.Weather(sample);
        ok=ok && ctx.Allows(CaelumAuthoredData.TOPIC_CLOUDY) && !ctx.Allows(CaelumAuthoredData.TOPIC_CLEAR);
        let city=new("CaelumBattleConsequences");
        city.Observed=true;city.Defeated=true;city.DeadShop[0]=true;
        ctx.Reports(city,false,2,true);
        ok=ok && !ctx.Shut && !ctx.Casualty && !ctx.Control;
        ctx.Reports(city,true,2,true);
        ok=ok && ctx.Shut && ctx.Casualty && ctx.Allows(CaelumAuthoredData.TOPIC_OCCUPIED);
        city.Won=true;ctx.Reports(city,true,1,true);
        ok=ok && ctx.Restoring && !ctx.OpenAgain && !ctx.Allows(CaelumAuthoredData.TOPIC_OCCUPIED);
        ctx.Reports(city,true,1,false);
        ok=ok && !ctx.Restoring && !ctx.Shut && ctx.OpenAgain && ctx.Allows(CaelumAuthoredData.TOPIC_UNITARIANS);
        let vendor=CaelumCityMerchant(Actor.Spawn("CaelumCityMerchant",(-110,0,0),NO_REPLACE));
        int food=CaelumAuthoredData.TOPIC_FOOD;
        ok=ok && CaelumSocialContext.Quote(u,vendor,food)==0 && !vendor.StockInitialized;
        vendor.StockInitialized=true;
        let ration=vendor.SeedSimple('CaelumFoodRation',CaelumCityData.CONSUMABLE_STOCK);
        ctx.Market(u,a,b);
        let session=new("CaelumCityTradeSession");session.Vendor=vendor;
        int cost=CaelumMerchantCoordinator.CityPrice(u,session,CaelumCityTradeSession.Value(ration));
        ok=ok && ctx.Vendor==vendor && ctx.Food==cost && cost>0 && !ctx.Water;
        ration.Amount=0;
        ok=ok && !CaelumSocialContext.Quote(u,vendor,food);
        vendor.Destroy();
        Console.Printf("DAILY FACTS %d quote %d shop %d",ok,ctx.Food,cost);
    }
    void Audit(CaelumSocialWorld w,CaelumPlayer u,int kind)
    {
        w.Finish();ClearGames(w);
        let host=w.People[0];
        let game=CaelumSocialCards.Start(host,kind);
        if(game==null)return;
        int events=0,steps=0;
        while(!game.Complete() && steps<2000)
        {
            if(!game.Step())return;
            steps++;
            if(game.EventTopic()<0)continue;
            let ctx=CaelumSocialContext.Read(u,host,host.Partner);
            int chosen=ctx.Choose(CaelumDailyRules.Dining,-1);
            if(CaelumAuthoredData.DailyTopic(chosen)!=game.EventTopic())return;
            events++;
        }
        if(!game.Complete())return;
        int winner=game.Winner(),x=game.Score(0),y=game.Score(1);
        if(kind==CaelumCardDuel.GAME_TRUCO && (Max(x,y)<CaelumTrucoRules.TARGET || winner!=(x>y?0:1)))return;
        if(kind==CaelumCardDuel.GAME_ESCOBA && (Max(x,y)<CaelumClassicGame.TARGET || winner!=(x>y?0:1)))return;
        if(kind==CaelumCardDuel.GAME_CASITA && winner!=(x==y?-1:x>y?0:1))return;
        if(kind==CaelumCardDuel.GAME_CHINCHON && Max(x,y)>=CaelumClassicGame.ELIMINATION && winner!=(x<y?0:1))return;
        Console.Printf("AUDIT PASS %d moves %d events %d winner %d",kind,steps,events,winner);
        ClearGames(w);
    }
    void TableGame(CaelumSocialWorld w,CaelumPlayer u,int kind,bool finish)
    {
        w.Finish();SampleWorld=null;
        let a=w.People[0];
        if(a==null || a.Partner==null)return;
        let b=a.Partner;
        if(kind>=0)
        {
            ClearGames(w);
            CaelumSocialCards.Start(a,kind);
        }
        if(a.Game==null){a=b;b=a.Partner;}
        let game=a.Game;
        if(game==null)return;
        int steps=0;
        while(finish && !game.Complete() && steps<2000)
        {
            if(!game.Step())break;
            steps++;
        }
        w.Begin(u,a,b,CaelumDailyRules.Dining);
        int topic=CaelumAuthoredData.DailyTopic(w.Group);
        bool valid=game.Complete() && topic==game.EventTopic() && w.First==(game.Lead()==0?a:b)
            && w.Points[0]==game.Score(game.Lead()) && w.Points[1]==game.Score(1-game.Lead())
            && CaelumTrucoMatch.View(u)==null && CaelumCardSeat.Read(u)==null;
        Console.Printf("DAILY CARDS %d complete %d valid %d steps %d winner %d scores %d %d topic %d",
            game.Game,game.Complete(),valid,steps,game.Winner(),game.Score(0),game.Score(1),topic);
    }
    void Strollers(CaelumSocialWorld w,CaelumPlayer u,bool single)
    {
        w.Finish();
        w.NextCheck=level.time+CaelumDailyRules.Late;
        w.NextChat=level.time+CaelumDailyRules.Late;
        u.SetOrigin((200,0,0),false);u.Angle=0;
        for(int i=0;i<3;i++)if(walkers[i]!=null)walkers[i].Destroy();
        for(int i=0;i<(single?1:2);i++)
        {
            vector3 p=(single?249:390,210-i*12,0);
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
        if(e.Name=="life_square")
        {
            for(int i=0;i<w.People.Size();i++)
            {
                let c=w.People[i];
                if(c==null || c.Partner==null)continue;
                let ctx=CaelumSocialContext.Read(u,c,c.Partner);
                if(!ctx.Square)continue;
                u.SetOrigin((CaelumDailyRules.SquarePath,Clamp(c.Pos.Y+(c.Pos.Y>768?-240:240),192,1408),0),false);
                u.Angle=u.AngleTo(c);
                w.Finish();w.Begin(u,c,c.Partner,0);
                Console.Printf("DAILY SQUARE %d %d %d sky %d topic %d label %s",ctx.Square,int(c.Pos.X),int(c.Pos.Y),
                    ctx.Sky,CaelumAuthoredData.DailyTopic(w.Group),c.GetTag(""));
                return;
            }
        }
        if(e.Name=="life_audit")Audit(w,u,e.Args[0]);
        if(e.Name=="life_tie")
        {
            for(int j=0;j<100;j++)
            {
                ClearGames(w);
                let a=w.People[0];
                let game=CaelumSocialCards.Start(a,CaelumCardDuel.GAME_CASITA);
                if(game==null)return;
                while(!game.Complete())if(!game.Step())return;
                if(game.Winner()<0)
                {
                    w.Begin(u,a,a.Partner,CaelumDailyRules.Dining);
                    bool tie=CaelumAuthoredData.DailyTopic(w.Group)==CaelumAuthoredData.TOPIC_DRAW &&
                        game.Score(0)==game.Score(1);
                    Console.Printf("DAILY TIE %d score %d attempt %d",tie,game.Score(0),j+1);
                    break;
                }
            }
            w.Finish();ClearGames(w);
        }
        if(e.Name=="life_natural")
        {
            w.Finish();ClearGames(w);
            let host=w.People[0];
            w.Begin(u,host,host.Partner,CaelumDailyRules.Dining);
            w.EndExchange();
            if(host.Game!=null)
            {
                host.Game.NextMove=level.time;
                w.PlayCards(host);
                bool live=host.Visual.Cue==CaelumGestures.G_CARDS || host.Partner.Visual.Cue==CaelumGestures.G_CARDS;
                let current=host.Game;
                CaelumSocialWorld.Greet(u,host);
                bool greeting=w.First==host && w.Second==null && w.Speaker==host && host.Game==current;
                Console.Printf("DAILY AUTO %d greeting %d",live && current!=null && current.NextMove>level.time,greeting);
            }
        }
        if(e.Name=="life_facts")TestContext(u,w.People[0],w.People[1]);
        if(e.Name=="life_reset" || e.Name=="life_game" || e.Name=="life_sample" || e.Name=="life_joy" || e.Name=="life_clap" || e.Name=="life_slam" || e.Name=="life_kiss" || e.Name=="life_hello" ||
            e.Name=="life_single" || e.Name=="life_walk")
        {
            if(presenter!=null)presenter.Destroy();
            for(int i=0;i<3;i++)if(walkers[i]!=null)walkers[i].Destroy();
            w.Finish();
            if(e.Name!="life_hello")ClearGames(w);
            SampleWorld=null;
            u.SetOrigin((-245,0,0),false);u.Angle=0;
        }
        if(e.Name=="life_game")TableGame(w,u,e.Args[0],e.Args[1]!=0);
        if(e.Name=="life_finish")TableGame(w,u,-1,true);
        if(e.Name=="life_sample")
        {
            int topic=PreviewTopic+1;
            if(topic>CaelumAuthoredData.TOPIC_LOSS)topic=CaelumAuthoredData.TOPIC_RAIN;
            Sample(w,u,topic);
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
                c.Home=(390+i*48,165-i*75,0);c.Destination=c.Home-(0,300,0);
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
