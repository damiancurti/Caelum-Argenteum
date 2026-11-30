version "4.14.2"
class CaelumRiverNodesProbe : StaticEventHandler
{
    override void NetworkProcess(ConsoleEvent event)
    {
        let player = players[event.Player].mo;
        if (!player) return;
        if (event.Name == "ca_river_grid")
        {
            CaelumRiverFragmentProbe.Check();
            int cols=50, rows=34, halfWidth=event.Args[0], halfHeight=event.Args[1];
            for (int y=0; y<rows; y++)
            {
                String row="";
                for (int x=0; x<cols; x++)
                {
                    vector2 p=(-halfWidth+(x+.5)*2*halfWidth/cols,-halfHeight+(y+.5)*2*halfHeight/rows);
                    row.AppendFormat(" %d", level.PointInSector(p).Index());
                }
                Console.Printf("ATLAS GRID %s %d%s",level.MapName,y,row);
            }
        }
        if (event.Name == "ca_river_drop")
        {
            player.SetOrigin((event.Args[0],event.Args[1],-80),false);
            player.Vel=(0,0,0);
        }
        if (event.Name == "ca_river_state")
        {
            Console.Printf("ATLAS PLAYER %s %.1f %.1f %.1f %d %.1f %d",level.MapName,
                player.Pos.X,player.Pos.Y,player.Pos.Z,player.CurSector.Index(),player.FloorZ,player.WaterLevel);
            let actors=ThinkerIterator.Create("CaelumSwimmingWildlife");
            CaelumSwimmingWildlife animal;
            while ((animal=CaelumSwimmingWildlife(actors.Next()))!=null)
                Console.Printf("ATLAS SWIMMER %s %.0f %.0f %d %.1f %d",animal.GetClassName(),
                    animal.Home.X,animal.Home.Y,animal.CurSector.Index(),animal.FloorZ,animal.WaterLevel);
        }
    }
}
