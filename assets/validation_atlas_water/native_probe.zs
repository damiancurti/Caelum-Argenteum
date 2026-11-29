class Atlas957WaterProbe : EventHandler
{
    bool running, reached, dryStart, waded, submerged, surfaced, resubmerged, completed;
    int stage, direction, savedQuality;
    double startX, routeY, midX, finishX;
    override void NetworkProcess(ConsoleEvent e)
    {
        let u=CaelumPlayer(players[e.Player].mo);
        if(u==null)return;
        if(e.Name=="atlas957_start")
        {
            startX=e.Args[0]; routeY=e.Args[1]; midX=e.Args[2];
            u.SetOrigin((startX,routeY,0),false); u.Vel=(0,0,0);
            direction=midX>startX?1:-1; u.Angle=direction>0?0:180;
            running=true; stage=0; savedQuality=-99;
            return;
        }
        if(e.Name=="atlas957_goal")finishX=e.Args[0];
        if(e.Name=="atlas957_up")stage=1;
        if(e.Name=="atlas957_down")stage=2;
        if(e.Name=="atlas957_exit")stage=3;
        if(e.Name=="atlas957_report")
            Console.Printf("WATER957 %s stage=%d pos=%.1f/%.1f/%.1f floor=%.1f vz=%.1f height=%.1f upcmd=%d level=%d dry=%d wade=%d deep=%d up=%d down=%d exit=%d quality=%d",
                level.MapName,stage,u.Pos.X,u.Pos.Y,u.Pos.Z,u.FloorZ,u.Vel.Z,u.Height,u.player.cmd.upmove,u.WaterLevel,dryStart,waded,submerged,surfaced,resubmerged,completed,savedQuality);
    }
    override void WorldTick()
    {
        let u=CaelumPlayer(players[0].mo); if(!running || u==null)return;
        if(!reached && abs(u.Pos.X-startX)<40 && u.WaterLevel==0)dryStart=true;
        if(u.WaterLevel>0 && u.WaterLevel<3)waded=true;
        // Normal player commands produce all horizontal and vertical motion.
        // Turn within the channel while observing immersion, then face the exit.
        if(stage<3)
        {
            u.Pitch=stage==1?-60:60;
            if(!reached && direction*(u.Pos.X-midX)>=-12)reached=true;
            if(stage==0 && u.WaterLevel==3) {submerged=true;savedQuality=CaelumWaterQuality.Source(u);}
            if(stage==1 && submerged && u.WaterLevel<3 && u.Pos.Z>u.FloorZ+32)surfaced=true;
            if(stage==2 && surfaced && u.WaterLevel==3)resubmerged=true;
            if(reached)
            {
                if(u.Pos.X<midX-16)u.Angle=0;
                if(u.Pos.X>midX+16)u.Angle=180;
            }
        }
        else
        {
            u.Pitch=0;
            int outDirection=finishX>midX?1:-1;
            if(!completed)u.Angle=outDirection>0?0:180;
            if(reached && outDirection*(u.Pos.X-finishX)>=-30 && u.WaterLevel==0 && abs(u.Pos.Z-u.FloorZ)<1)
                completed=true;
            if(completed)
            {
                if(u.Pos.X<finishX-16)u.Angle=0;
                if(u.Pos.X>finishX+16)u.Angle=180;
            }
        }
    }
}
