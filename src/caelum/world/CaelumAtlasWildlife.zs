// Fauna ambiental. Cada ejemplar conserva su refugio y recorrido en el guardado.
class CaelumAtlasWildlife : Actor
{
    Vector2 Home;
    int Rest, Steps;
    virtual double Stride() { return 0; }
    virtual double RangeFromHome() { return 0; }
    virtual int WildlifeRoll(int lo,int hi) { return Random[AtlasFauna](lo,hi); }

    override void PostBeginPlay()
    {
        Super.PostBeginPlay();
        Home=Pos.XY;
        Rest=WildlifeRoll(2,9);
    }
    void Observe()
    {
        if(Rest>0){Rest--;return;}
        bool fleeing=false;
        Angle+=WildlifeRoll(-60,60);
        for(int p=0;p<MAXPLAYERS;p++)
        {
            if(!playeringame[p] || players[p].mo==null)continue;
            Vector2 away=Pos.XY-players[p].mo.Pos.XY;
            if(away.Length()>0 && away.Length()<RangeFromHome())
            {
                Angle=VectorAngle(away.X,away.Y);
                fleeing=true;
                break;
            }
        }
        Steps=WildlifeRoll(12,36);
        // La huida usa el mismo paso físico. Solo cambia el ciclo de apoyo de las patas.
        if(fleeing && FindState("Run")!=null)SetStateLabel("Run");
        else SetStateLabel("Walk");
    }
    void Roam()
    {
        if(Steps<=0)
        {
            Rest=WildlifeRoll(4,12);
            SetStateLabel("Spawn");
            return;
        }
        Steps--;
        Vector2 next=Pos.XY+(Cos(Angle),Sin(Angle))*Stride();
        if((next-Home).Length()>RangeFromHome())
        {
            Vector2 back=Home-Pos.XY;
            Angle=VectorAngle(back.X,back.Y);
            return;
        }
        if(!TravelTo(next))Angle+=WildlifeRoll(90,160);
    }

    virtual bool TravelTo(Vector2 next)
    {
        let sector=level.PointInSector(next);
        return sector!=null && Abs(sector.floorplane.ZatPoint(next)-FloorZ)<=8 && TryMove(next,false);
    }
    Default
    {
        +NOBLOCKMAP
        -SOLID
        -SHOOTABLE
        -COUNTKILL
        RenderRadius 54;
    }
}

// El cóndor planea dentro del espacio libre de su sector y mantiene su radio de campeo.
class CaelumSoaringWildlife : CaelumAtlasWildlife
{
    Default { +NOGRAVITY }
    double SoaringZ(Vector2 xy)
    {
        let sec=level.PointInSector(xy);
        double low=sec.floorplane.ZatPoint(xy);
        return Min(low+RangeFromHome()/2,sec.ceilingplane.ZatPoint(xy)-Height);
    }
    override void PostBeginPlay()
    {
        Super.PostBeginPlay();
        SetOrigin((Pos.X,Pos.Y,SoaringZ(Pos.XY)),false);
    }
    override bool TravelTo(Vector2 xy)
    {
        double z=SoaringZ(xy);
        if(Abs(z-Pos.Z)>MaxStepHeight || !TryMove(xy,false))return false;
        SetOrigin((Pos.X,Pos.Y,z),false);
        return true;
    }
}

// Mantiene el lomo a la altura del plano líquido que realmente ocupa esa orilla.
class CaelumSwimmingWildlife : CaelumAtlasWildlife
{
    Default { +NOGRAVITY }
    bool, double SurfaceAt(Vector2 xy)
    {
        let sec=level.PointInSector(xy);
        if(sec==null)return false,0;
        for(int i=0;i<sec.Get3DFloorCount();i++)
        {
            let f=sec.Get3DFloor(i);
            if(f!=null && (f.flags&(F3DFloor.FF_EXISTS|F3DFloor.FF_SWIMMABLE))==(F3DFloor.FF_EXISTS|F3DFloor.FF_SWIMMABLE))
                return true,Max(sec.floorplane.ZatPoint(xy),f.top.ZatPoint(xy)-Height/2);
        }
        return false,0;
    }
    override void PostBeginPlay()
    {
        Super.PostBeginPlay();
        bool wet;double z;
        [wet,z]=SurfaceAt(Pos.XY);
        if(wet)SetOrigin((Pos.X,Pos.Y,z),false);
    }
    override bool TravelTo(Vector2 xy)
    {
        bool wet;double z;
        [wet,z]=SurfaceAt(xy);
        if(!wet || !TryMove(xy,false))return false;
        SetOrigin((Pos.X,Pos.Y,z),false);
        return true;
    }
}
