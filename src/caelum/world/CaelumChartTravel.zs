// La carta conserva las visitas de cada personaje. Un guardado anterior sólo
// acredita lugares que ya constaban en el diario y la posición al cargar.
class CaelumChartRoute : Object
{
    const REVISION = 1;
    const COUNT = CaelumAtlasData.COUNT;
    int StartSheet, Target, Entry, EdgeCount, Special, Legs[81], Edges[81];
    double RoadKm, SeaKm;
    String Blocked;
    int Obstacle;

    static clearscope int Here(String map)
    {
        if(map=="MAP03" || map=="CABARRAS")return 3;
        if(map=="CABAIRES" || map=="CABAPLAN")return 4;
        if(map=="MAP01")return 1;
        if(map=="MAP02")return 2;
        if(map.Left(4)!="CAAT")return 0;
        int n=map.Mid(4).ToInt();
        return n>=5 && n<=COUNT && CaelumAtlasData.Destination(n)==map?n:0;
    }
    static clearscope CaelumPersistentCharacterState Record(CaelumPlayer user)
    {return user==null?null:CaelumPersistentCharacterState(user.FindInventory('CaelumPersistentCharacterState'));}
    static clearscope bool Known(CaelumPlayer user,int n)
    {
        let rec=Record(user);
        return rec!=null && n>=1 && n<=COUNT && rec.ChartVisits[n-1];
    }
    static play void Observe(CaelumPersistentCharacterState rec)
    {
        if(rec.ChartRevision>=REVISION && rec.ChartObservedMap==level.MapName)return;
        rec.ChartObservedMap=level.MapName;
        if(rec.ChartRevision<REVISION)
        {
            rec.ChartVisits[0]=rec.WorldLocationVisited[CaelumWorldCatalogue.LOCATION_MANSION];
            rec.ChartVisits[1]=rec.WorldLocationVisited[CaelumWorldCatalogue.LOCATION_SEWERS];
            rec.ChartVisits[2]=rec.WorldLocationVisited[CaelumWorldCatalogue.LOCATION_PORT];
            rec.ChartVisits[3]=rec.WorldLocationVisited[CaelumWorldCatalogue.LOCATION_BUENOS_AIRES];
            rec.ChartRevision=REVISION;
        }
        int n=Here(level.MapName);
        if(n>0)rec.ChartVisits[n-1]=true;
        // No se presupone el permiso por haber llegado a la Luna por consola.
        if(n==78 && !rec.ChartPass)
        {
            let site=CaelumAtlasSite.Journal();
            if(site!=null && site.Resolved)rec.ChartPass=true;
        }
    }

    static clearscope int Control(CaelumPlayer user,int sheet)
    {
        if(sheet!=3 || !Known(user,sheet))return 0;
        let city=CaelumBattleConsequences.View(user);
        if(city==null || !city.Observed)return 0;
        if(city.Defeated && !city.Won)return 2;
        return city.Won?1:0;
    }
    static clearscope String Barrier(CaelumPlayer user,int a,int b)
    {
        if(!Known(user,b))return "CA_CHART_UNSEEN";
        if((a==3 || b==3) && CaelumBattleConsequences.Closed(user))return "CA_CHART_CLOSED";
        if(a==78 && b==79 && !Record(user).ChartPass)return "CA_CHART_PASS";
        return "";
    }

    // Dijkstra acotado a los enlaces del atlas, sólo al elegir un destino.
    // Se prefieren rutas transitables. Las vedadas se dibujan con su primer corte.
    void Trace(CaelumPlayer user,int dest)
    {
        StartSheet=Here(level.MapName);Target=dest;
        RoadKm=SeaKm=0;Special=EdgeCount=Obstacle=Entry=0;Blocked="";
        if(dest<1 || dest>COUNT || StartSheet<1){Blocked="CA_CHART_OUT";return;}
        if(StartSheet==Target){Blocked="CA_CHART_HERE";return;}
        if(StartSheet<3 || dest<3){Blocked="CA_CHART_STORY";return;}
        int prior[81],penalty[81],first[81];double lengths[81];bool done[81];
        for(int n=0;n<=COUNT;n++){prior[n]=-1;penalty[n]=COUNT+1;lengths[n]=0;done[n]=false;first[n]=-1;}
        for(int e=CaelumChartData.LINKS-1;e>=0;e--)first[CaelumChartData.FromSheet(e)]=e;
        penalty[StartSheet]=0;
        for(int step=0;step<COUNT;step++)
        {
            int a=0;
            for(int i=3;i<=COUNT;i++)if(!done[i] && (penalty[i]<penalty[a]
                || (penalty[i]==penalty[a] && lengths[i]<lengths[a])))a=i;
            if(!a || a==Target)break;
            done[a]=true;
            for(int j=first[a];j>=0 && j<CaelumChartData.LINKS && CaelumChartData.FromSheet(j)==a;j++)
            {
                int b=CaelumChartData.ToSheet(j);
                int cost=penalty[a]+int(Barrier(user,a,b)!="");
                double km=lengths[a]+CaelumChartData.Km(j);
                if(cost<penalty[b] || (cost==penalty[b] && km<lengths[b]))
                {prior[b]=j;penalty[b]=cost;lengths[b]=km;}
            }
        }
        int pos=Target;
        while(pos!=StartSheet && EdgeCount<COUNT)
        {
            int j=prior[pos];if(j<0){Blocked="CA_CHART_OUT";return;}
            if(!EdgeCount)Entry=CaelumChartData.Entry(j);
            Edges[EdgeCount]=j;Legs[EdgeCount++]=pos;
            pos=CaelumChartData.FromSheet(j);
        }
        Legs[EdgeCount]=pos;
        for(int i=EdgeCount-1;i>=0;i--)
        {
            int edge=Edges[i];double km=CaelumChartData.Km(edge);
            if(km<=0)Special++;
            else if(CaelumChartData.Ship(edge))SeaKm+=km;
            else RoadKm+=km;
            if(Blocked=="")
            {
                Blocked=Barrier(user,Legs[i+1],Legs[i]);
                if(Blocked!="")Obstacle=Legs[i];
            }
        }
        if(Blocked=="" && RoadKm>0 && SeaKm>0)Blocked="CA_CHART_TRANSFER";
    }
    double Distance() const {return RoadKm+SeaKm;}
    int TravelMode() const {return SeaKm>0?CaelumJourneyState.MODE_SHIP:CaelumJourneyState.MODE_FOOT;}
}

class CaelumChartTravel : Object play
{
    static bool Ready(CaelumPlayer user,int dest)
    {
        if(user==null || !CaelumPlayerAuthority.CanMutate(user) || !user.CharacterCreationComplete
            || user.CreationWizardOpen || user.CombatChannelModeActive || !CaelumCooperativeTravel.BodyReady(user)
            || !CaelumBattleConsequences.AllowDeparture(user,false) || !CaelumSewerMaze.CanLeave(user)
            || CaelumTransportTrip.Aboard(user) || !LevelInfo.MapExists(CaelumAtlasPassage.MapFor(dest)))return false;
        let rec=user.GetPersistentCharacterState(false);
        let journey=CaelumJourneyState.Get(user);
        let booking=CaelumTransportBooking.Find(user);
        if(booking!=null && booking.Ticket!=null && booking.Ticket.Active())return false;
        if(rec==null || !rec.ProfileCommitted || rec.WorldPendingConnection!=0
            || (journey!=null && journey.Status==CaelumJourneyState.STATUS_DEPARTED))return false;
        String reason=CaelumJourneyRules.BlockReason(user);
        if(reason!=""){CaelumAtlasSite.Say(user,reason);return false;}
        return true;
    }
    static bool Check(CaelumCooperativeTravel vote,CaelumPlayer user)
    {
        if(!Ready(user,vote.ChartTarget))return false;
        let route=new("CaelumChartRoute");route.Trace(user,vote.ChartTarget);
        if(route.Blocked!="" || route.Entry!=vote.Entry || route.EdgeCount!=vote.ChartSteps
            || route.TravelMode()!=vote.Mode || route.Distance()!=vote.ChartKm)return false;
        for(int i=0;i<route.EdgeCount;i++)if(route.Edges[i]!=vote.ChartEdges[i])return false;
        return true;
    }
    static bool Propose(CaelumPlayer user,int from,int dest)
    {
        if(dest<3 || dest>CaelumAtlasData.COUNT || from!=CaelumChartRoute.Here(level.MapName)
            || from<3 || !Ready(user,dest))return false;
        let route=new("CaelumChartRoute");route.Trace(user,dest);
        if(route.Blocked!=""){CaelumAtlasSite.Say(user,route.Blocked);return false;}
        let vote=CaelumCooperativeTravel.Draft(user,false,true);
        if(vote==null || vote.AliveMask!=vote.Mask)return false;
        vote.Kind=CaelumCooperativeTravel.CHART;vote.ChartTarget=dest;
        vote.Destination=CaelumAtlasPassage.MapFor(dest);vote.Entry=route.Entry;
        vote.ChartKm=route.Distance();vote.Mode=route.TravelMode();vote.Connection=0;
        vote.ChartSteps=route.EdgeCount;
        for(int i=0;i<route.EdgeCount;i++)vote.ChartEdges[i]=route.Edges[i];
        bool okay,changed;[okay,changed]=vote.PreparePlans(false);
        if(!okay || vote.Interrupted){vote.ReleasePlans();return false;}
        return vote.Publish();
    }
}
