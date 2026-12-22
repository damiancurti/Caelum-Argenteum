// La interfaz sólo emite aceptación/rechazo de una revisión concreta.
class CaelumCooperativeTravelEvents : StaticEventHandler
{
    override void UiTick()
    {
        if(consoleplayer<0 || gamestate!=GS_LEVEL || menuactive!=0)return;
        if(CaelumJusticeTransit.Active()){Menu.SetMenu('CaelumJusticeTravelMenu');return;}
        let vote=CaelumCooperativeTravel.View(CaelumPlayer(players[consoleplayer].mo));
        if(vote!=null && vote.Opened)Menu.SetMenu('CaelumCooperativeTravelMenu');
    }
    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name=="ca_justice_cancel")
        {
            let user=CaelumPlayerAuthority.FromNetworkPlayer(e.Player,true);
            let pending=CaelumJusticeTransit.View();if(user!=null && pending!=null)pending.Cancel();return;
        }
        if(e.Name=="ca_chart_propose")
        {
            let traveler=CaelumPlayerAuthority.FromNetworkPlayer(e.Player);
            if(traveler!=null && !CaelumChartTravel.Propose(traveler,e.Args[0],e.Args[1]))
                CaelumAtlasSite.Say(traveler,"CA_CHART_UNSAFE");
            return;
        }
        if(e.Name!="ca_cooperative_travel")return;
        let user=CaelumPlayerAuthority.FromNetworkPlayer(e.Player,true);
        let vote=CaelumCooperativeTravel.View(user);
        if(e.Args[0]==CaelumArena.TEAM){CaelumArena.ChangeTeam(vote,user,e.Args[1]);return;}
        if(vote!=null)vote.Request(user,e.Args[0],e.Args[1]);
    }
}
class CaelumCooperativeTravelMenu : ListMenu
{
    int Focus,SentSerial,SentOperation;
    static CaelumPlayer User(){return consoleplayer<0?null:CaelumPlayer(players[consoleplayer].mo);}
    static String L(String key){return StringTable.Localize(key,false);}
    override void Init(Menu parent,ListMenuDescriptor desc)
    {Super.Init(parent,desc);DontDim=true;DontBlur=true;mParentMenu=null;SentSerial=-1;}
    void Send(int operation)
    {
        let vote=CaelumCooperativeTravel.View(User());
        if(vote==null || (SentSerial==vote.Serial && SentOperation==operation))return;
        SentSerial=vote.Serial;SentOperation=operation;
        EventHandler.SendNetworkEvent("ca_cooperative_travel",operation,vote.Serial);
    }
    override void Ticker()
    {let vote=CaelumCooperativeTravel.View(User());if(vote==null || !vote.Opened)Close();}
    override bool MenuEvent(int key,bool fromcontroller)
    {
        if(key==MKEY_Up || key==MKEY_Down)Focus=1-Focus;
        else if(key==MKEY_Enter)Send(Focus==0?CaelumCooperativeTravel.ACCEPT:CaelumCooperativeTravel.CANCEL);
        else if(key==MKEY_Back)Send(CaelumCooperativeTravel.CANCEL);
        return true;
    }
    override bool OnUIEvent(UIEvent e)
    {
        if(e.type==UIEvent.Type_Char && (e.KeyChar==116 || e.KeyChar==84)){Send(CaelumArena.TEAM);return true;}
        return Super.OnUIEvent(e);
    }
    override void Drawer()
    {
        Screen.Dim(0x080E12,0.92,0,0,Screen.GetWidth(),Screen.GetHeight());
        CaelumTrucoMenu.Text(22,24,L("CA_COOP_TRAVEL_TITLE"),Font.CR_GOLD);
        CaelumTrucoMenu.Wrap(22,60,730,L("CA_COOP_TRAVEL_HELP"));
        let vote=CaelumCooperativeTravel.View(User());if(vote==null)return;
        String target=vote.Kind==CaelumCooperativeTravel.ABANDON?L("CA_COOP_TRAVEL_ABANDON")
            :vote.Kind==CaelumCooperativeTravel.ARENA?L(CaelumArenaData.NameKey(vote.ArenaVenue))
            :vote.Kind==CaelumCooperativeTravel.ARENA_RETURN?L("CA_ARENA_RETURN")
            :vote.Kind==CaelumCooperativeTravel.LIMBO?L("CA_FOOL_JOURNEY_DESTINATION")
            :vote.Kind==CaelumCooperativeTravel.LIMBO_RETURN?L("CA_FOOL_JOURNEY_RETURN")
            :vote.Kind==CaelumCooperativeTravel.TUTORIAL?L("CA_COOP_RETURN_DESTINATION")
            :vote.Kind==CaelumCooperativeTravel.ATLAS && vote.AtlasPortal!=null?vote.AtlasPortal.TargetName()
            :vote.Kind==CaelumCooperativeTravel.CHART?CaelumChartData.Title(vote.ChartTarget)
            :vote.Kind==CaelumCooperativeTravel.HOUSE?L("CA_COOP_TRAVEL_HOUSE")
            :L(CaelumWorldCatalogue.ConnectionNameKey(vote.Connection));
        if(vote.Kind==CaelumCooperativeTravel.DISEMBARK)
        {
            int location=CaelumWorldCatalogue.LocationForMap(vote.Destination);
            target=CaelumWorldCatalogue.IsLocation(location)?L(CaelumWorldCatalogue.LocationNameKey(location))
                :String.Format(L("CA_COOP_TRAVEL_ROADSIDE"),vote.Ride!=null?vote.Ride.CoveredKm():0);
        }
        CaelumTrucoMenu.Text(22,125,String.Format(L("CA_COOP_TRAVEL_TARGET"),target));
        if(vote.Kind==CaelumCooperativeTravel.LIMBO)
            CaelumTrucoMenu.Wrap(22,155,730,String.Format(L(vote.FoolDevilPayment?"CA_FOOL_JOURNEY_HEALTH":"CA_FOOL_JOURNEY_COST"),
                CaelumConstants.TAROT_ACTIVATION_ANIMA*(vote.FoolDevilPayment?CaelumMajorArcanaData.DEVIL_COST:1),CaelumConstants.TAROT_COOLDOWN_SECONDS));
        if(vote.Kind==CaelumCooperativeTravel.ARENA)
        {
            CaelumTrucoMenu.Wrap(22,155,730,L(vote.ArenaMode==0?"CA_ARENA_INDIVIDUAL":"CA_ARENA_TEAMS_HELP"));
            int slot=vote.Slot(User());
            if(vote.ArenaMode==1 && slot>=0)CaelumTrucoMenu.Text(22,215,String.Format(L("CA_ARENA_YOUR_TEAM"),vote.ArenaTeams[slot]+1));
        }
        if(vote.IsTransport())
        {
            int slot=vote.Slot(User());int fare=slot>=0 && (vote.AliveMask&(1<<slot))!=0?vote.Fare:0;
            CaelumTrucoMenu.Text(22,155,String.Format(L("CA_COOP_TRAVEL_FARE"),fare));
            if(vote.Kind==CaelumCooperativeTravel.DISEMBARK)
                CaelumTrucoMenu.Text(22,185,L("CA_COOP_TRAVEL_DISEMBARK"));
            else if(vote.Kind==CaelumCooperativeTravel.BOARD && vote.Ride!=null)
                CaelumTrucoMenu.Text(22,185,String.Format(L("CA_COOP_TRAVEL_DEPARTURE"),Max(0,vote.Ride.Departure-vote.Ride.Stamp)/3600));
        }
        if(vote.Elapsed>0)
        {
            CaelumTrucoMenu.Text(22,155,String.Format(L("CA_COOP_TRAVEL_PACE"),vote.Pace,CaelumJourneyRules.Duration(vote.Elapsed)));
            int slot=vote.Slot(User());let plan=slot>=0?vote.Plans[slot]:null;
            if(plan!=null)CaelumTrucoMenu.Text(22,185,String.Format(L("CA_COOP_TRAVEL_COST"),
                plan.Available.FoodSpent,plan.Available.WaterSpent,plan.Available.ContainerSpent));
        }
        if(vote.Interrupted)CaelumTrucoMenu.Wrap(22,215,730,L("CA_COOP_TRAVEL_RISK"));
        if(vote.JusticeWaiting)CaelumTrucoMenu.Wrap(22,215,730,L("CA_JUSTICE_RETURN_WAIT"));
        int yes=0,total=0;
        for(int i=0;i<MAXPLAYERS;i++){if((vote.RequiredMask()&(1<<i))!=0)total++;if((vote.Accepted&vote.RequiredMask()&(1<<i))!=0)yes++;}
        CaelumTrucoMenu.Text(22,270,String.Format(L("CA_COOP_TIME_VOTES"),yes,total));
        CaelumTrucoMenu.Text(22,310,(Focus==0?"> ":"  ")..L("CA_COOP_TRAVEL_ACCEPT"));
        CaelumTrucoMenu.Text(22,340,(Focus==1?"> ":"  ")..L("CA_COOP_TIME_REJECT"));
    }
}

class CaelumJusticeTravelMenu : ListMenu
{
    override void Init(Menu parent,ListMenuDescriptor desc)
    {Super.Init(parent,desc);DontDim=true;DontBlur=true;mParentMenu=null;}
    override void Ticker(){if(!CaelumJusticeTransit.Active())Close();}
    override bool MenuEvent(int key,bool fromcontroller)
    {
        if(key==MKEY_Enter || key==MKEY_Back)EventHandler.SendNetworkEvent("ca_justice_cancel");
        return true;
    }
    override void Drawer()
    {
        Screen.Dim(0x080E12,0.92,0,0,Screen.GetWidth(),Screen.GetHeight());
        CaelumTrucoMenu.Wrap(22,60,730,StringTable.Localize("CA_JUSTICE_RETURN_WAIT",false));
        CaelumTrucoMenu.Text(22,180,"> "..StringTable.Localize("CA_COOP_TIME_REJECT",false));
    }
}
