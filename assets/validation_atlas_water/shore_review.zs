class AtlasShoreReview : StaticEventHandler
{
    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name!='atlas_shore')return;
        let visitor=players[e.Player].mo;
        if(!visitor)return;
        visitor.SetOrigin((e.Args[0],e.Args[1],0),false);
        visitor.Vel=(0,0,0);
        visitor.Angle=e.Args[2];
        visitor.Pitch=0;
    }
}
