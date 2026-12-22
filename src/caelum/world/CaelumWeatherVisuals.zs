// Efectos locales y efímeros. Sin actores auxiliares, búsquedas de población ni azar compartido.
class CaelumWeatherVisuals : Object play
{
    vector2 Previous;
    int NextPrint;
    bool Planted,LeftFoot;
    String World;
    static vector2 Drift(CaelumPlayer user,CaelumThermalState air)
    {
        if(air.WindSheltered)return (0,0);
        let weather=CaelumWeatherState.Get(user);
        if(weather==null || weather.Current==null || !weather.Current.Available)return (0,0);
        double direction=weather.Current.WindFromDegrees;
        double rate=Min(CaelumWeatherArt.DRIFT_LIMIT,weather.Current.WindSpeedKmh*CaelumWeatherArt.DRIFT_GAIN);
        return (-Sin(direction)*rate,-Cos(direction)*rate);
    }
    static void Exhale(CaelumPlayer user,vector2 wind)
    {
        vector2 forward=(Cos(user.Angle),Sin(user.Angle));
        for(int i=-2;i<=2;i++)
        {
            vector2 point=forward*(16+Abs(i)) + (-forward.Y,forward.X)*i;
            vector2 speed=forward*(0.52+0.05*i)+wind;
            user.A_SpawnParticle(CaelumWeatherArt.VAPOR,0,TICRATE-Abs(i)*2,3.+Abs(i),
                0,point.X,point.Y,user.player.ViewHeight-5,speed.X,speed.Y,0.14+0.035*i,0,0,0,0.095);
        }
    }
    static void Track(CaelumPlayer user,vector2 point,bool snow)
    {
        vector2 forward=(Cos(user.Angle),Sin(user.Angle));
        vector2 across=(-forward.Y,forward.X);
        for(int i=-3;i<=3;i++)
        {
            if(i==-1)continue;
            vector2 part=point+forward*i;
            for(int side=-1;side<=1;side++)
            {
                vector2 offset=part+across*side*(i>0?1.03:0.76);
                user.A_SpawnParticle(snow?CaelumWeatherArt.SNOW:CaelumWeatherArt.MUD,0,
                    CaelumWeatherArt.MARK_LIFE,2.0,0,offset.X,offset.Y,0.38,0,0,0,0,0,0,0.75);
            }
        }
    }
    void Walk(CaelumPlayer user,CaelumThermalState air,int now)
    {
        if(air.Roof || user.CurSector==null || user.WaterLevel>0 || Abs(user.Pos.Z-user.FloorZ)>0.5)
        {Planted=false;return;}
        if(!Planted || level.MapName!=World)
        {Previous=user.Pos.XY;Planted=true;World=level.MapName;NextPrint=now;return;}
        if(now<NextPrint || (Previous-user.Pos.XY).Length()<CaelumWeatherArt.STRIDE)return;
        Previous=user.Pos.XY;NextPrint=now+CaelumWeatherArt.STEP;
        let ground=user.GetFloorTerrain();
        String flat=TexMan.GetName(user.CurSector.GetTexture(Sector.floor));
        bool snow=CaelumWeatherArt.SnowField(flat);
        if(!snow && (air.RainMmHour<=0 || !CaelumWeatherArt.SoftGround(ground.TerrainName,flat)))return;
        double width=CaelumWeatherArt.FOOT_WIDTH*(LeftFoot?1:-1);
        Track(user,(-Sin(user.Angle)*width,Cos(user.Angle)*width),snow || air.AirC<=0);
        LeftFoot=!LeftFoot;
    }
    static void Speck(CaelumPlayer user,int now,bool drip,vector2 wind)
    {
        double arc=user.Angle+Sin(now*51.)*35;
        double radius=drip?user.Radius:48+20*Cos(now*13.);
        double height=user.player.ViewHeight+(drip?-8:20*Sin(now*23.));
        user.A_SpawnParticle(drip?CaelumWeatherArt.RAIN:CaelumWeatherArt.DUST,0,
            drip?CaelumWeatherArt.STEP:TICRATE*2,drip?1.1:0.5,0,Cos(arc)*radius,Sin(arc)*radius,height,
            wind.X+0.04*Sin(now),wind.Y+0.04*Cos(now),drip?-1.5:-0.04,0,0,drip?-0.12:0.,drip?0.34:0.18);
    }
    void Step(CaelumPlayer user)
    {
        int now=level.maptime;
        if(now%CaelumWeatherArt.DROPS || user.health<=0 || user.WaterLevel>=3 ||
            user.player==null || !user.CharacterCreationComplete || user.CreationWizardOpen)return;
        let option=CVar.GetCVar("ca_weather_art",user.player);
        if(option!=null && !option.GetBool())return;
        let air=CaelumThermalBody.Get(user);
        if(air==null || !air.Available)return;
        Walk(user,air,now);
        if(now%CaelumWeatherArt.PULSE<CaelumWeatherArt.DROPS && air.CanBreathe && air.AirC<=0)
            Exhale(user,Drift(user,air));
        if(now%CaelumWeatherArt.STEP==0 && air.Roof && air.WindSheltered)Speck(user,now,false,(0,0));
        if(now%CaelumWeatherArt.STEP==0 && air.WetnessPercent>0 && user.WaterLevel==0
            && air.WetnessPercent>=(now*23)%100)Speck(user,now,true,Drift(user,air));
    }
}
