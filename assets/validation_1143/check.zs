// Prueba aislada sin recortes del plantel, con el reloj adelantado al asedio.
class CA1143Probe : EventHandler
{
    int Age,Peak;
    bool Low,High;
    override void WorldLoaded(WorldEvent e)
    {
        Console.Printf("HUB1143 %s %d %d",level.MapName,e.IsReopen,e.IsSaveGame);
    }
    void TestSlots()
    {
        let check=new("CaelumSiegeSlots");
        for(int n=1;n<=MAXPLAYERS;n++)
        {
            check.Reset(n);
            Console.Printf("GROUP1143 %d %d %d",n,check.Available(true),check.Available(false));
        }
        check.Reset(1);check.Raiders=CaelumConstants.SIEGE_COMBATANT_LIMIT;check.Guards=1;
        Console.Printf("OLD1143 %d %d",check.Available(true),check.Available(false));
    }
    void Report(String label,CaelumPortSiege p,CaelumPopulationState pop)
    {
        let r=p.Reinforcements;let roster=CaelumHouseResidents.Get();
        let s=pop.SiegeSlots;
        Console.Printf("LIMIT1143 %s %d %d %d %d %d %d %d %d %d %d %d %d %d %d",label,
            Age,pop.LivingCombatants,pop.HighDensity,s.Raiders,s.Guards,s.Outside,
            r!=null?r.Successful:-1,r!=null?r.Remaining:-1,r!=null?r.Pending:-1,
            roster!=null?roster.Unresolved:-1,Peak,Low,High,CaelumPlayer(players[0].mo).CaCityDetail);
    }
    override void WorldTick()
    {
        Age++;
        let p=CaelumPortSiege.Get();
        let pop=CaelumPopulationState.Get();
        let user=CaelumPlayer(players[0].mo);
        if(p==null || user==null || pop==null || pop.SiegeSlots==null)return;
        user.bInvulnerable=true;
        int count=pop.LivingCombatants;
        Peak=Max(Peak,count);
        if(Age==70)
        {
            TestSlots();Report("peace",p,pop);
            let clock=CaelumWorldClock.Get(user,true);
            let cal=CaelumCalendarState.Get(user,true);
            cal.EnsureCampaign(clock);
            cal.SetAnchor(clock,CaelumCityWorld.SiegeDay(),CaelumCityData.SIEGE_HOUR*CaelumWorldClock.TicsPerHour()-1,false);
        }
        if(count==199 && !Low){Low=true;Report("lower",p,pop);}
        if(count==200 && !High){High=true;Report("upper",p,pop);}
        if(Age%100==0 && Age<=1600)Report("step",p,pop);
        if(Age==360 && p.SiegeStarted)
        {
            let r=p.Reinforcements;
            for(int i=0;i<6;i++)r.Opportunity(p);
            Report("burst",p,pop);
        }
        if(Age==750)Report("save",p,pop);
        if(Age==835)Report("before",p,pop);
        if(Age==850)
        {
            Report("restored",p,pop);
            let r=p.Reinforcements;
            r.Opportunity(p);
            Report("blocked",p,pop);
            for(int i=p.Attackers.Size()-1;i>0;i--)
            {
                let a=p.Attackers[i].Body;
                if(a!=null && a.health>0){a.DamageMobj(null,null,1000000,'None',DMG_FORCED);break;}
            }
            for(int j=p.Defenders.Size()-1;j>=0;j--)
            {
                let g=p.Defenders[j];if(g==null || g.health<=0 || g==p.Subcaptain)continue;
                g.DamageMobj(null,null,1000000,'None',DMG_FORCED);break;
            }
        }
        if(Age==851)
        {
            Report("vacancies",p,pop);
            p.Reinforcements.Opportunity(p);
            p.Reinforcements.Opportunity(p);
            Report("refill",p,pop);
        }
        if(Age==1180)Report("end",p,pop);
        if(Age==1200)
        {
            let battle=new("CaelumAbsentBattle");p.AbsentBattle=battle;
            double now=CaelumBattleDirector.CivilNow(p);
            battle.Capture(p,user,now);battle.Busy=true;
            battle.RefreshSlots();
            let slots=battle.AwaySlots;
            Console.Printf("AWAY1143 open %d %d %d",slots.Raiders,slots.Guards,slots.Outside);
            battle.Interval(now+1,1);
            Console.Printf("AWAY1143 closed %d %d %d",slots.Raiders,slots.Guards,slots.Outside);
        }
    }
}
