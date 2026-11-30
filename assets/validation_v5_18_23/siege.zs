class CaelumSiegeSurvey : EventHandler
{
    int Age;
    void Camera(int view)
    {
        let user=players[0].mo;
        int gate=view==4?2:view==5?1:3;
        double yaw=CaelumBarracasFrontData.GateOutward(gate);
        vector3 outward=(Cos(yaw),Sin(yaw),0);
        vector3 pos=CaelumBarracasFrontData.GatePoint(gate)-outward*CaelumPortData.ROUTE_RADIUS*(view==3?12:2);
        user.SetOrigin(pos,false);user.FindFloorCeiling();user.SetOrigin((pos.X,pos.Y,user.FloorZ),false);
        user.Angle=yaw;user.Pitch=view==2?89:0;user.Vel=(0,0,0);
    }
    void Mark(String phase,int view)
    {
        let pop=CaelumPopulationState.Get();let siege=CaelumPortSiege.Get();
        Console.Printf("PERF940 %s %d %d %.3f %d %d %d",phase,view,level.time,MSTimeF(),
            pop==null?-1:pop.LivingCombatants,siege==null?0:siege.Attackers.Size(),siege==null?0:siege.Defenders.Size());
    }
    override void WorldTick()
    {
        Age++;let user=CaelumPlayer(players[0].mo);if(user==null)return;
        if(Age==16){user.bInvulnerable=true;Camera(0);}
        if(Age==100)Mark("BEGIN",0);
        if(Age==450)Mark("END",0);
        if(Age==520)
        {
            let clock=CaelumWorldClock.Get(user,true);let calendar=CaelumCalendarState.Get(user,true);
            calendar.EnsureCampaign(clock);calendar.SetAnchor(clock,CaelumCityWorld.SiegeDay(),
                CaelumCityData.SIEGE_HOUR*CaelumWorldClock.TicsPerHour()-1,false);
        }
        if(Age==650)Mark("BEGIN",6);
        if(Age==1350)Mark("END",6);
        int shift=Age-3900;if(shift<0 || shift>=5*810)return;
        int slot=shift/810;int view=1+(slot+ORDER)%5;int offset=shift%810;
        if(offset==0)Camera(view);
        if(offset==55)Mark("BEGIN",view);
        if(offset==755)Mark("END",view);
    }
}
