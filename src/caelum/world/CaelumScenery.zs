// Una sola vista compartida por mapa. Los techos y las reglas del clima no dependen de la cámara.
class CaelumScenery : Object play
{
    int Sheet,View,LastDate,LastMinute,LastRegion,LastSeed;
    CaelumWeatherSample Forecast;
    bool SingleLayer;
    CaelumSunlightMap Sunlight;

    void Begin()
    {
        Sheet=CaelumChartRoute.Here(level.MapName);
        View=CaelumSceneryData.Landscape(Sheet);
        if(Sheet==0 && (level.MapName=="TCOAST" || CaelumTransportSceneData.IsRural(level.MapName)
            || CaelumTransportSceneData.IsStage(level.MapName)))
            View=CaelumSceneryData.Corridor(level.MapName);
        LastMinute=-1;
        if(View<0)Inferno();
        // El motor guarda LEVEL_DOUBLESKY en el mapa de cada partida. En un mapa
        // anterior ambos cielos eran CABASKY. Se mantiene una capa opaca al volver a guardar.
        SingleLayer=View>0 && level.skytexture1==level.skytexture2;
        if(SingleLayer)
        {
            let fair=TexMan.CheckForTexture("CCFAIR",TexMan.Type_Wall);
            if(fair.IsValid())level.ChangeSky(fair,fair);
        }
    }

    void Inferno()
    {
        // Estos tres recintos solo tienen cuatro caras exteriores. Se conserva la colisión.
        let stone=TexMan.CheckForTexture("CAHELROK",TexMan.Type_Flat);
        let fire=TexMan.CheckForTexture("CAHELFL",TexMan.Type_Wall);
        if(!stone.IsValid() || !fire.IsValid())return;
        let size=TexMan.GetScaledSize(fire);
        for(int s=0;s<level.sectors.Size();s++)
            level.sectors[s].SetTexture(Sector.ceiling,stone,false);
        for(int i=0;i<level.lines.Size();i++)
        {
            let edge=level.lines[i];
            if(edge.sidedef[1]!=null || edge.sidedef[0]==null)continue;
            let surface=edge.sidedef[0];
            if(edge.special==9)edge.special=0;
            surface.SetTexture(Side.mid,fire);
            surface.Flags|=Side.WALLF_ABSLIGHTING|Side.WALLF_NOFAKECONTRAST;
            surface.Light=255;
            double h=surface.sector.ceilingplane.ZatPoint(edge.v1.p)-surface.sector.floorplane.ZatPoint(edge.v1.p);
            surface.SetTextureYScale(Side.mid,size.Y/Max(1.,h));
            surface.SetTextureXScale(Side.mid,size.Y/Max(1.,h));
        }
    }

    void Sync(CaelumWeatherState weather)
    {
        if(View<0)return;
        if(weather==null || weather.SampleMinute<0 || weather.SampleDate<0)return;
        if(LastMinute==weather.SampleMinute && LastDate==weather.SampleDate
            && LastSeed==weather.Seed && LastRegion==weather.Region)return;
        LastMinute=weather.SampleMinute;
        LastDate=weather.SampleDate;
        LastSeed=weather.Seed;
        LastRegion=weather.Region;
        if(View==0 && LastRegion<=0)return;
        let sample=weather.Outside;
        // Sin estación explícita se consulta el pronóstico del mismo atlas, sin tocar la exposición.
        if(sample==null || !sample.Available || sample.DuskHour==sample.DawnHour)
        {
            if(Forecast==null)Forecast=new("CaelumWeatherSample");
            int fallback=Sheet>0?CaelumChartData.Climate(Sheet):
                CaelumWeatherRules.RegionForLocation(CaelumWorldCatalogue.LOCATION_COAST);
            Forecast.EvaluateRegion(LastRegion>0?LastRegion:fallback,LastDate,
                LastMinute*(CaelumWorldClock.TicsPerHour()/60),LastSeed);
            sample=Forecast;
        }
        if(sample.Available)Display(sample,LastMinute/60.);
        else if(View>0)SetLayers("D","FAIR",false);
    }

    void Display(CaelumWeatherSample sample,double hour)
    {
        if(sample.DuskHour>sample.DawnHour)
        {
            if(Sunlight==null)Sunlight=CaelumSunlightMap.Open();
            if(Sunlight!=null)Sunlight.Apply(CaelumLightData.Daylight(sample,hour));
        }
        if(View<=0)return;
        bool night=hour<sample.DawnHour || hour>sample.DuskHour;
        bool twilight=Min(Abs(hour-sample.DawnHour),Abs(hour-sample.DuskHour))<CaelumSceneryData.TWILIGHT;
        bool rain=sample.PrecipitationMmPerHour>0;
        bool snow=rain && sample.AirTemperatureC<=0;
        String light=night?"N":snow?"S":rain?"R":twilight?"T":"D";
        String clouds=night?(rain?"DARK":"NIGHT"):snow?"SNOW":rain?"RAIN":twilight?"DUSK":
            sample.CloudFraction>=CaelumSceneryData.CLOUD_COVER?"FAIR":"CLEAR";
        SetLayers(light,clouds,sample.WindSpeedKmh>=CaelumWeatherRules.CALM_KMH);
    }

    void SetLayers(String light,String clouds,bool windy)
    {
        let land=TexMan.CheckForTexture(String.Format("CAH%02d%s",View,light),TexMan.Type_Wall);
        let sky=TexMan.CheckForTexture("CC"..clouds,TexMan.Type_Wall);
        if(SingleLayer)land=sky;
        if(!land.IsValid() || !sky.IsValid())return;
        if(level.skytexture1!=land || level.skytexture2!=sky)level.ChangeSky(land,sky);
        // El desplazamiento nativo usa tiempo absoluto. Cambiar de velocidad cada
        // minuto provocaría saltos de fase incluso con variaciones mínimas del viento.
        level.skyspeed2=windy?CaelumSceneryData.WIND_SCROLL:0;
        level.skyspeed1=SingleLayer?level.skyspeed2:0;
    }
}
