// Vista de taller. No se altera el estado meteorológico ni se concede equipo.
class WeatherArtQA : EventHandler
{
    int Scene,Viewer;
    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name!="qa_atmosphere")return;
        Viewer=e.Player;Scene=e.Args[0];
        Console.Printf("ChartQA weather art sample=%d",Scene);
    }
    override void WorldTick()
    {
        if(!Scene || Viewer!=consoleplayer)return;
        let user=CaelumPlayer(players[Viewer].mo);
        if(user==null || user.player==null)return;
        int now=level.maptime;
        if(now%TICRATE==0)
        {
            CaelumWeatherVisuals.Exhale(user,(0.08,0.01));
            vector2 ahead=(Cos(user.Angle),Sin(user.Angle));
            vector2 right=(ahead.Y,-ahead.X);
            for(int i=1;i<=3;i++)
            {
                CaelumWeatherVisuals.Track(user,ahead*(i*17+20)-right*(8+i%2*5),false);
                CaelumWeatherVisuals.Track(user,ahead*(i*17+20)+right*(8+i%2*5),true);
            }
        }
        if(now%6==0)CaelumWeatherVisuals.Speck(user,now,true,(0.08,0.01));
    }
}
