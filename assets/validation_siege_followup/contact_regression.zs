// Motor real, mismo escenario para la versión de control y el candidato.
class SiegeContactFixtureGate : CaelumGateBlocker
{
    Default { Radius 8; Height 16; }
}
class SiegeContactFixtureVehicle : CaelumVehiclePart
{
    Default { Radius 8; Height 16; }
}
class SiegeContactRegression : EventHandler
{
    int Passed,Failed;

    void Check(bool valid,String label)
    {
        if(valid)Passed++;else Failed++;
        Console.Printf("CONTACT_FOLLOWUP %s %s",valid ? "PASS" : "FAIL",label);
    }

    static bool Near(double value,double expected){return Abs(value-expected)<1e-9;}

    static Actor FindPart(int tid)
    {
        let it=ActorIterator.Create(tid);
        return it.Next();
    }

    static CaelumContaminationContact Link(Actor a,Actor b)
    {
        let record=CaelumContaminationContacts.Get(a);
        if(record!=null)for(int i=0;i<record.Pairs.Size();i++)
        {
            let pair=record.Pairs[i];
            if(pair!=null && ((pair.First==a && pair.Second==b) || (pair.First==b && pair.Second==a)))return pair;
        }
        return null;
    }

    static CaelumContaminationState PreparePart(Actor part,double value,double ambient,double stamp)
    {
        CaelumContaminationObject.Register(part);
        let store=CaelumContaminationStorage.Get(part,true);
        if(store==null || store.Exposure==null)return null;
        store.Concentration=value;
        let node=store.Exposure;
        node.Ready=true;node.Revision=4;node.Stamp=stamp;node.HistoryStamp=stamp;
        node.HistoryReady=true;node.HistoryVariable=false;
        node.HistoryAmbient=ambient;node.HistoryArea=1;node.HistoryNoWash=true;
        node.NextUpdate=level.maptime+TICRATE*60;
        return store;
    }

    void Exercise(Actor a,Actor b,Actor c,CaelumWorldClock clock)
    {
        double area=CaelumContaminationData.BODY_CONTACT_M2;
        double feet=CaelumContaminationData.FOOT_CONTACT_M2;
        a.SetOrigin((160,160,0),false);b.SetOrigin((176,160,0),false);c.SetOrigin((192,160,0),false);
        CaelumContaminationContacts.Collision(a,b);CaelumContaminationContacts.Collision(b,c);
        let ab=Link(a,b),bc=Link(b,c);
        Check(ab!=null && ab==Link(b,a) && bc!=null && bc==Link(c,b),"two links have one identity per pair");
        if(ab==null || bc==null)return;
        double origin=CaelumThermalRuntime.Stamp(clock);
        ab.ClockReady=bc.ClockReady=true;ab.LastStamp=bc.LastStamp=origin;
        let first=PreparePart(a,20,75,origin),middle=PreparePart(b,20,0,origin),last=PreparePart(c,20,0,origin);
        if(first==null || middle==null || last==null){Check(false,"native exposures available");return;}
        clock.DayTics+=7;
        double now=CaelumThermalRuntime.Stamp(clock),elapsed=now-origin;
        double expectedA=CaelumContaminationRules.AfterContact(20,75,1,elapsed);
        double expectedB=CaelumContaminationRules.AfterContact(20,expectedA,area,elapsed);
        double expectedC=CaelumContaminationRules.AfterContact(20,expectedB,area,elapsed);
        ab.Tick();bc.Tick();
        Check(Near(first.Concentration,expectedA) && Near(middle.Concentration,expectedB)
            && Near(last.Concentration,expectedC) && expectedC>20,"equal starting doses, divergent exposure and a same-tic dirty chain");
        Check(first.Exposure.HistoryStamp==now && middle.Exposure.HistoryStamp==now && last.Exposure.HistoryStamp==now,
            "all three exposure intervals close at the actual clock stamp");
        ab.Tick();bc.Tick();
        Check(Near(middle.Concentration,expectedB) && Near(last.Concentration,expectedC),"repeated clock stamp applies zero extra dose");

        CaelumContaminationStorage.Set(c,91);
        ab.LastStamp=bc.LastStamp=origin;
        bc.Tick();ab.Tick();
        expectedB=CaelumContaminationRules.AfterContact(expectedB,91,area,elapsed);
        double higher=Max(expectedA,expectedB),lower=Min(expectedA,expectedB);
        lower=CaelumContaminationRules.AfterContact(lower,higher,area,elapsed);
        Check(Near(last.Concentration,91) && Near(Max(first.Concentration,middle.Concentration),higher)
            && Near(Min(first.Concentration,middle.Concentration),lower),"a fresh write at an already settled stamp propagates in callback order");

        double before=middle.Concentration;
        clock.DayTics-=4;double earlier=CaelumThermalRuntime.Stamp(clock);
        bc.Tick();
        Check(bc.LastStamp==earlier && middle.Concentration==before && middle.Exposure.HistoryStamp==now,
            "clock rollback rebases the contact without rewinding stored dose or exposure");
        clock.DayTics+=2;double resumed=CaelumThermalRuntime.Stamp(clock);
        bc.Tick();
        expectedB=CaelumContaminationRules.AfterContact(before,91,area,resumed-earlier);
        Check(Near(middle.Concentration,expectedB) && middle.Exposure.HistoryStamp==now,
            "forward contact resumes before the older environmental stamp");

        c.SetOrigin((b.Pos.X,b.Pos.Y,b.Pos.Z+b.Height),false);
        clock.DayTics+=2;bc.Tick();
        expectedB=CaelumContaminationRules.AfterContact(expectedB,91,feet,now-resumed);
        Check(Near(middle.Concentration,expectedB),"a moved part now uses the foot contact area");
        c.SetOrigin((260,160,0),false);bc.LastCollisionTic=level.maptime-1;bc.Tick();
        Check(Link(b,c)==null && Link(c,b)==null,"separation retires both endpoint subscriptions");
        CaelumContaminationContacts.Detach(a);
        Check(Link(a,b)==null && Link(b,a)==null,"explicit detach retires both endpoint subscriptions");
        CaelumContaminationContacts.Collision(a,b);
        Check(Link(a,b)!=null && Link(a,b)==Link(b,a),"rejoining creates one active pair");
    }

    override void NetworkProcess(ConsoleEvent e)
    {
        bool reload=e.Name=="ca_followup_contact_load";
        if(!reload && e.Name!="ca_followup_contact_start")return;
        Passed=Failed=0;
        let world=CaelumThermalWorld.Get();
        let user=CaelumPlayer(players[e.Player].mo);
        let clock=CaelumWorldClock.Get(user,true);
        if(world==null || clock==null){Check(false,"fixture has a world clock");return;}
        Actor a,b,c;
        if(reload)
        {
            a=FindPart(990151);b=FindPart(990152);c=FindPart(990153);
            Check(a!=null && b!=null && c!=null && Link(a,b)!=null && Link(a,b)==Link(b,a) && Link(b,c)==null,
                "save restores the attached pair once and leaves the separated pair detached");
        }
        else
        {
            a=Actor.Spawn("SiegeContactFixtureGate",(160,160,0),NO_REPLACE);
            b=Actor.Spawn("SiegeContactFixtureVehicle",(176,160,0),NO_REPLACE);
            c=Actor.Spawn("SiegeContactFixtureGate",(192,160,0),NO_REPLACE);
            if(a!=null && b!=null && c!=null)
            {a.ChangeTid(990151);b.ChangeTid(990152);c.ChangeTid(990153);CaelumVehiclePart(b).Structure=a;}
        }
        if(a==null || b==null || c==null){Check(false,"fixture pieces available");return;}
        let previous=world.ReferenceClock;int previousDay=clock.CompletedDays,previousTics=clock.DayTics;
        world.ReferenceClock=clock;clock.CompletedDays=0;clock.DayTics=3500;
        Exercise(a,b,c,clock);
        clock.CompletedDays=previousDay;clock.DayTics=previousTics;world.ReferenceClock=previous;
        Console.Printf("CONTACT_FOLLOWUP RESULT %s passed=%d failed=%d",reload?"load":"fresh",Passed,Failed);
    }
}
