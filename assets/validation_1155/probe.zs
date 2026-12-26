class CA1155Barrier : Actor
{
    Default { Radius 36; Height 40; +SOLID +NOGRAVITY }
    States { Spawn: TNT1 A -1; Stop; }
}
class CA1155Probe : EventHandler
{
    Actor witch, wall, lens;
    bool passed, used, autonomous;
    double high;
    override void ConsoleProcess(ConsoleEvent e)
    {
        if(e.Name=='qa_close')while(Menu.GetCurrentMenu()!=null)Menu.GetCurrentMenu().Close();
    }
    override void NetworkProcess(ConsoleEvent e)
    {
        let u=CaelumPlayer(players[0].mo);
        if(u==null)return;
        if(e.Name=='qa_start')
        {
            u.CharacterCreationComplete=true;
            u.CreationWizardOpen=false;
            u.bInvulnerable=true;
            u.bNotarget=true;
            u.CurrentHunger=u.CurrentThirst=u.CurrentSleep=u.CurrentLucidity=100;
            u.PersistCharacterState();
            u.player.cheats|=CF_TOTALLYFROZEN;
            let hud=CaelumHUDOverlay(EventHandler.Find("CaelumHUDOverlay"));
            if(hud!=null && level.MapName!="MAP01")hud.HUDFont=null;
            if(level.MapName=="MAP01")
            {
                let controller=CaelumMainM00QuestController(EventHandler.Find("CaelumMainM00QuestController"));
                if(controller!=null)Console.Printf("PROBE revision %d",controller.MansionDiningRevision);
                let table=CaelumDiningWorld.Find(105);
                if(table==null){Console.Printf("PROBE missing table");return;}
                let p=CaelumSmokingPipe(ThinkerIterator.Create("CaelumSmokingPipe").Next());
                if(p==null){Console.Printf("PROBE missing pickup");return;}
                Console.Printf("PROBE table %d height %.2f surface %.2f",table.LayoutSlot,p.Pos.Z,table.SurfaceHeight());
                u.SetOrigin(p.Pos+(48,0,-table.SurfaceHeight()),false);
                u.Vel=(-6,0,0);
                u.Angle=180;
                return;
            }
            u.SetOrigin((250,0,0),false);
            u.Angle=180;
            u.bNotarget=false;
            wall=Actor.Spawn("CA1155Barrier",(0,0,0),NO_REPLACE);
            witch=Actor.Spawn("CaelumBestiary001",(-160,0,0),NO_REPLACE);
            witch.Angle=0;witch.Target=u;
            autonomous=e.Args[0]!=0;
            if(autonomous)
            {
                for(int i=-5;i<=5;i++)if(i!=0)
                    Actor.Spawn("CA1155Barrier",(0,i*2*wall.Radius,0),NO_REPLACE);
                witch.SetState(witch.SeeState);
            }
            Console.Printf("PROBE air %d gravity %d land %d",witch.bFloat,witch.bNoGravity,GetDefaultByType("CaelumBestiary002").bFloat);
            lens=Actor.Spawn("MapSpot",(0,-265,62),NO_REPLACE);lens.bNoGravity=true;lens.Angle=90;
            u.player.camera=lens;
        }
        if(e.Name=='qa_pipe')
        {
            let pipe=CaelumSmokingPipe(u.FindInventory("CaelumSmokingPipe"));
            if(pipe==null)
            {
                let test=CaelumSmokingPipe(ThinkerIterator.Create("CaelumSmokingPipe").Next());
                Console.Printf("PROBE pickup failed delta %.2f",u.Distance2D(test));
                return;
            }
            if(lens==null)
            {
                lens=Actor.Spawn("MapSpot",u.Pos+(-33,46,42),NO_REPLACE);
                lens.bNoGravity=true;lens.Angle=lens.AngleTo(u);u.player.camera=lens;
            }
            if(used)u.player.camera=u;
            let around=BlockThingsIterator.Create(u, u.Radius*2);
            while(around.Next())
            {
                let other=around.thing;
                if(other!=null && other!=u && other.Height>u.Height/2 && u.Distance2D(other)<u.Radius*2)
                    Console.Printf("PROBE near %s %.1f",other.GetClassName(),u.Distance2D(other));
            }
            used=true;
            u.RefreshFormalInventorySnapshot();
            for(int i=0;i<u.FormalInventoryEntryCount;i++)
            {
                if(u.GetFormalInventoryEntryAt(i)!=pipe)continue;
                u.FormalInventorySelectionIndex=i;
                u.ActivateFormalInventorySelection();
                break;
            }
            Console.Printf("PROBE pipe %d weight %.3f cue %d",pipe.Amount,pipe.GetUnitWeight(),u.VisualPipeUntil-level.time);
        }
        if(e.Name=='qa_reload')
        {
            let controller=CaelumMainM00QuestController(EventHandler.Find("CaelumMainM00QuestController"));
            if(controller!=null)controller.MansionDiningRevision=2;
        }
        if(e.Name=='qa_end')
        {
            if(witch!=null)Console.Printf("PROBE over %d peak %.1f now %.1f %.1f %.1f",passed,high,witch.Pos.X,witch.Pos.Y,witch.Pos.Z);
            if(level.MapName=="MAP01")
            {
                let controller=CaelumMainM00QuestController(EventHandler.Find("CaelumMainM00QuestController"));
                if(controller!=null)Console.Printf("PROBE migrated %d",controller.MansionDiningRevision);
                let it=ThinkerIterator.Create("CaelumSmokingPipe");int n=0;
                while(it.Next()!=null)n++;
                Console.Printf("PROBE total %d",n);
            }
        }
    }
    override void WorldTick()
    {
        if(witch==null)
        {
            let u=CaelumPlayer(players[0].mo);
            if(lens!=null && u!=null && level.time%28==0)
                Console.Printf("PROBE pose %d frame %d slot %d",CaelumSmokingPipe.Pose(u),u.frame,u.VisualCardKey);
            return;
        }
        // Se aísla la traslación nativa, sin las decisiones del ataque a distancia.
        if(!autonomous && witch.Pos.X<130)
        {
            witch.Target=players[0].mo;
            witch.Angle=0;
            witch.MoveDir=0;
            witch.MoveCount=10;
            witch.A_Chase(null,null);
        }
        if(abs(witch.Pos.X)<=wall.Radius && abs(witch.Pos.Y)<=(autonomous?11:1)*wall.Radius && witch.Pos.Z>=wall.Height)
            passed=true;
        high=Max(high,witch.Pos.Z);
    }
}
