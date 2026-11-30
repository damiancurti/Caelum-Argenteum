// Fauna ambiental. Cada ejemplar conserva su refugio y recorrido en el guardado.
class CaelumAtlasWildlife : Actor
{
    Vector2 Home;
    int Rest, Steps;
    virtual double Stride() { return 0; }
    virtual double RangeFromHome() { return 0; }

    override void PostBeginPlay()
    {
        Super.PostBeginPlay();
        Home=Pos.XY;
        Rest=Random[AtlasFauna](2,9);
    }
    void Observe()
    {
        if(Rest>0){Rest--;return;}
        Angle+=Random[AtlasFauna](-60,60);
        for(int p=0;p<MAXPLAYERS;p++)
        {
            if(!playeringame[p] || players[p].mo==null)continue;
            Vector2 away=Pos.XY-players[p].mo.Pos.XY;
            if(away.Length()>0 && away.Length()<RangeFromHome())
            {
                Angle=VectorAngle(away.X,away.Y);
                break;
            }
        }
        Steps=Random[AtlasFauna](12,36);
        SetStateLabel("Walk");
    }
    void Roam()
    {
        if(Steps<=0)
        {
            Rest=Random[AtlasFauna](4,12);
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
        let sector=level.PointInSector(next);
        double floor=sector.floorplane.ZatPoint(next);
        if(Abs(floor-FloorZ)>8 || !TryMove(next,false))
            Angle+=Random[AtlasFauna](90,160);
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
