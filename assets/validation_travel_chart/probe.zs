version "4.14.2"
// Isolated inventory fixture. Never package into the game.
class ChartQA : EventHandler
{
    override void ConsoleProcess(ConsoleEvent e)
    {
        if(e.Name=="qa_confirm")
        {
            let current=CaelumChartMenu(Menu.GetCurrentMenu());
            if(current!=null)current.Propose();
            return;
        }
        if(e.Name=="qa_pins")
        {
            let menu=CaelumChartMenu(Menu.GetCurrentMenu());
            if(menu==null || menu.ScaleFactor<=0){Console.Printf("ChartQA FAIL chart not open");return;}
            int previous=menu.Selected;
            int count=0;
            for(int i=1;i<=CaelumAtlasData.COUNT;i++)
            {
                int x=int(menu.LeftEdge+CaelumChartData.LongitudeX(i)*menu.ScaleFactor);
                int y=int(menu.TopEdge+CaelumChartData.LatitudeY(i)*menu.ScaleFactor);
                menu.MouseEvent(Menu.MOUSE_Click,x,y);
                menu.MouseEvent(Menu.MOUSE_Release,x,y);
                if(menu.Selected!=i)Console.Printf("ChartQA FAIL click %d selected %d",i,menu.Selected);
                else count++;
            }
            int cx=int(menu.LeftEdge+CaelumChartData.AMBA_X*menu.ScaleFactor);
            int cy=int(menu.TopEdge+CaelumChartData.AMBA_Y*menu.ScaleFactor);
            int local=0;
            for(int n=1;n<=CaelumAtlasData.COUNT;n++)
            {
                if(!CaelumChartData.Metropolitan(n))continue;
                menu.MouseEvent(Menu.MOUSE_Click,cx,cy);
                menu.MouseEvent(Menu.MOUSE_Release,cx,cy);
                if(menu.Selected!=n)Console.Printf("ChartQA FAIL AMBA circle %d selected %d",n,menu.Selected);
                menu.MenuEvent(Menu.MKEY_Right,false);
                menu.MenuEvent(Menu.MKEY_Left,false);
                if(menu.Selected!=n)Console.Printf("ChartQA FAIL keys %d",n);
                local++;
            }
            menu.SelectPlace(previous);
            Console.Printf("ChartQA pin hits=%d AMBA=%d",count,local);
            return;
        }
        if(e.Name!="qa_pick")return;
        let chart=CaelumChartMenu(Menu.GetCurrentMenu());
        if(chart!=null && e.Args[0]>0 && e.Args[0]<=80)chart.SelectPlace(e.Args[0]);
    }
    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name.Left(3)!="qa_")return;
        let user=CaelumPlayer(players[e.Player].mo);
        let r=CaelumChartRoute.Record(user);
        if(r==null){Console.Printf("ChartQA FAIL no character");return;}
        int here=CaelumChartRoute.Here(level.MapName);
        if(e.Name=="qa_seed")
        {
            for(int i=0;i<80;i++)r.ChartVisits[i]=true;
            r.ChartPass=e.Args[0]>0;
            if(e.Args[1]>0)
            {
                let city=CaelumBattleConsequences.Get(user,true);
                if(city!=null)
                {
                    city.Observed=true;city.Defeated=e.Args[1]==2;city.Won=e.Args[1]==1;
                    city.RecoveryCivil=-1;city.DefeatCivil=-1;
                }
            }
        }
        if(e.Name=="qa_unvisit")r.ChartVisits[e.Args[0]-1]=false;
        if(e.Name=="qa_check" || e.Name=="qa_seed" || e.Name=="qa_ready")
        {
            int dest=e.Name=="qa_seed"?4:e.Args[0];
            let route=new("CaelumChartRoute");route.Trace(user,dest);
            Console.Printf("ChartQA HERE=%d visited=%d target=%d known=%d blocked=%s legs=%d km=%.3f special=%d pass=%d",
                here,CaelumChartRoute.Known(user,here),dest,CaelumChartRoute.Known(user,dest),route.Blocked,route.EdgeCount,route.Distance(),route.Special,r.ChartPass);
            if(e.Name=="qa_ready")
            {
                int hp=user.health;double food=user.CurrentHunger,water=user.CurrentThirst;
                let clock=CaelumWorldClock.Get(user);
                int days=clock.CompletedDays,tics=clock.DayTics;
                bool okay=CaelumChartTravel.Propose(user,here,dest);
                let vote=CaelumCooperativeTravel.View(user);
                Console.Printf("ChartQA proposed=%d reason=%s ready=%d pace=%.4f elapsed=%d health=%d food=%d water=%d",okay,CaelumJourneyRules.BlockReason(user),
                    CaelumChartTravel.Ready(user,dest),CaelumJourneyRules.WalkingKmh(user),vote!=null?vote.Elapsed:0,hp,food,water);
                if(vote!=null && e.Args[1]!=0)
                {
                    bool cancel=e.Args[1]==2;
                    if(e.Args[1]==3)r.ChartVisits[dest-1]=false;
                    bool applied=vote.Request(user,cancel?CaelumCooperativeTravel.CANCEL:CaelumCooperativeTravel.ACCEPT,vote.Serial);
                    Console.Printf("ChartQA result=%d cancel=%d committed=%d",applied,cancel,vote.Committed);
                }
                if((vote==null || !vote.Committed) && (hp!=user.health || food!=user.CurrentHunger || water!=user.CurrentThirst || days!=clock.CompletedDays || tics!=clock.DayTics))
                    Console.Printf("ChartQA FAIL cost before commit");
            }
        }
    }
}