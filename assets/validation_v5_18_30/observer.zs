class Caelum953Probe : StaticEventHandler
{
    int Age;
    PROFILE_OVERLAY
    override void WorldLoaded(WorldEvent e) { Age=0; }
    void Report(String side)
    {
        let port=CaelumPortSiege.Get(); let c=CaelumPopulationState.Get();
        int a=0,d=0,am=0,dm=0,items=0,count=0;
        double sx=0,sy=0;int hp=0;
        if(port==null || c==null)return;
        for(int i=0;i<port.Attackers.Size();i++)
        {
            let e=port.Attackers[i];
            if(e!=null && !e.Exited && e.Body!=null && e.Body.health>0 && e.Body.bShootable){a++;sx+=e.Body.Pos.X;sy+=e.Body.Pos.Y;hp+=e.Body.health;}
        }
        for(int i=0;i<port.Defenders.Size();i++)
        {
            let body=port.Defenders[i];
            if(body!=null && body.health>0 && body.bShootable){d++;sx+=body.Pos.X;sy+=body.Pos.Y;hp+=body.health;}
        }
        for(int i=0;i<port.Machines.Size();i++)if(port.Machines[i]!=null && port.Machines[i].health>0)am++;
        for(int i=0;i<port.Guns.Size();i++)if(port.Guns[i]!=null && port.Guns[i].health>0)dm++;
        let it=ThinkerIterator.Create("Actor"); Actor body;
        while((body=Actor(it.Next()))!=null){count++;if(body is "Inventory")items++;}
        Console.Printf("CA953 %s t=%d ms=%.3f census=%d a=%d d=%d machines=%d guns=%d actors=%d inventory=%d",side,level.time,MSTimeF(),c.LivingCombatants,a,d,am,dm,count,items);
        Console.Printf("CA953_STATE %s x=%.3f y=%.3f hp=%d things=%d walls=%d flats=%d timescale=%.3f",side,sx,sy,hp,CVar.GetCVar("gl_render_things").GetBool(),CVar.GetCVar("gl_render_walls").GetBool(),CVar.GetCVar("gl_render_flats").GetBool(),CVar.GetCVar("i_timescale").GetFloat());
        let houses=CaelumHouseResidents.Get();let reinforcements=port.Reinforcements;
        if(reinforcements!=null && houses!=null)Console.Printf("CA953_DEPLOY %s tic=%d admitted=%d pending=%d remaining=%d opportunities=%d unresolved=%d emitting=%d",side,level.time,reinforcements.Successful,reinforcements.Pending,reinforcements.Remaining,reinforcements.Opportunities,houses.Unresolved,houses.DeploymentPending);
        Console.Printf("CA953_DENSITY %s %d",side,c.HighDensity);
    }
    override void WorldTick()
    {
        Age++;
        AUX_CONTROL
        DEPLOY_MARKS
        if(Age==BEGIN_TIC)Report("BEGIN");
        if(Age==END_TIC)Report("END");
    }
}
