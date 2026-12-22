version "4.14.2"

// Solo en el paquete de prueba. No modifica la simulación meteorológica.
class HorizonQA : EventHandler
{
    CaelumWeatherSample Preview;
    int Mode;

    void Apply(CaelumScenery scene)
    {
        if(Mode<=0 || Preview==null)return;
        scene.Display(Preview,Mode==4 || Mode==7?22:Mode==6?18.5:12);
    }

    override void WorldTick()
    {
        if(Mode<=0)return;
        let ticker=CaelumWorldClockTicker(StaticEventHandler.Find("CaelumWorldClockTicker"));
        if(ticker && ticker.Scenery)Apply(ticker.Scenery);
    }

    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name!="qa_sky" && e.Name!="qa_weather")return;
        let user=players[e.Player].mo;
        let ticker=CaelumWorldClockTicker(StaticEventHandler.Find("CaelumWorldClockTicker"));
        if(!user || !ticker || !ticker.Scenery){Console.Printf("FAIL ticker");return;}
        let view=ticker.Scenery;
        Mode=e.Args[0];
        if(Mode==9)
        {
            // Buscar un episodio del pronóstico real en una copia de prueba de la partida.
            Mode=0;
            let weather=CaelumWeatherState.Get(CaelumPlayer(user));
            if(!weather || weather.Region<=0){Console.Printf("FAIL no weather station");return;}
            let test=new("CaelumWeatherSample");
            for(int key=1;key<=32748;key++)
            {
                test.EvaluateRegion(weather.Region,weather.SampleDate,
                    weather.SampleMinute*(CaelumWorldClock.TicsPerHour()/60),key);
                if(test.PrecipitationMmPerHour>0 && test.AirTemperatureC>0)
                {
                    weather.Seed=key;
                    weather.SampleMinute=-1;
                    view.LastMinute=-1;
                    Console.Printf("Forecast mm/h=%.4f wind=%.2f",test.PrecipitationMmPerHour,test.WindSpeedKmh);
                    return;
                }
            }
            Console.Printf("FAIL no rain found");
            return;
        }
        if(Mode>0)
        {
            Preview=new("CaelumWeatherSample");
            Preview.DawnHour=7;Preview.DuskHour=19;Preview.AirTemperatureC=Mode==5?-2:15;
            Preview.CloudFraction=Mode==1?0:1;
            Preview.PrecipitationMmPerHour=Mode==3 || Mode==5 || Mode==7?1:0;
            Preview.WindSpeedKmh=Mode==1 || Mode==8?0:20;
            Apply(view);
        }
        else
        {
            view.LastMinute=-1;
            view.Sync(CaelumWeatherState.Get(CaelumPlayer(user)));
        }
        if(e.Name=="qa_sky"){user.Angle=e.Args[1];user.Pitch=e.Args[2];}
        Console.Printf("SKY map=%s code=%d sheet=%d visual=%d V=%.6f sky=%s/%s angle=%d",level.MapName,Mode,view.Sheet,view.View,
            level.skyspeed2,TexMan.GetName(level.skytexture1),TexMan.GetName(level.skytexture2),e.Args[1]);
    }
}
