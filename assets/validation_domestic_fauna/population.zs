class DomesticPopulationCheck : StaticEventHandler
{
    override void WorldTick()
    {
        if(level.Time==1)CheckPopulation(0);
    }
    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name!="domestic_check")return;
        CheckPopulation(e.Args[0]);
    }
    void CheckPopulation(int mode)
    {
        int id=CaelumDomesticAnimalHomes.MapIndex(level.MapName);
        int expected=id<0?0:CaelumDomesticAnimalHomes.CountFor(id);
        int seen=0,found=0;
        bool valid=true;
        CaelumDomesticAnimal specimen;
        let animals=ThinkerIterator.Create("CaelumDomesticAnimal");
        CaelumDomesticAnimal a;
        while((a=CaelumDomesticAnimal(animals.Next()))!=null)
        {
            found++;
            bool matched=false;
            for(int i=0;i<expected;i++)
            {
                vector3 spot=CaelumDomesticAnimalHomes.Spot(id,i);
                if(a.Home!=spot.XY || a.GetClass()!=CaelumDomesticAnimalHomes.Breed(id,i))continue;
                if((seen&(1<<i))!=0)valid=false;
                seen|=1<<i;
                if(i==0)specimen=a;
                matched=true;
                break;
            }
            if(!matched || a.bShootable || a.bSolid || a.bCountKill || a.WaterLevel!=0 ||
               a.CurSector==null || a.FloorZ < -16 || a.FloorZ > 16)valid=false;
        }
        let markers=ThinkerIterator.Create("CaelumDomesticAnimalRoster");
        int count=0;
        CaelumDomesticAnimalRoster marker;
        while((marker=CaelumDomesticAnimalRoster(markers.Next()))!=null)
        {
            count++;
            if(marker.PopulationRevision!=1 || marker.InstalledSlots!=seen)valid=false;
        }
        valid=valid && found==expected && count==(expected>0?1:0);
        if(specimen!=null && mode==1)
        {
            specimen.SetOrigin((specimen.Home.X+9,specimen.Home.Y,specimen.Pos.Z),false);
            specimen.Angle=147;specimen.Rest=77;specimen.Steps=11;specimen.Tics=-1;
        }
        if(mode==2)
            valid=valid && specimen!=null && specimen.Pos.X==specimen.Home.X+9 && specimen.Angle==147 &&
                  specimen.Rest==77 && specimen.Steps==11 && specimen.Tics==-1;
        Console.Printf("DOMESTIC1015 %s map=%s mode=%d animals=%d markers=%d",valid?"PASS":"FAIL",level.MapName,mode,found,count);
    }
}
