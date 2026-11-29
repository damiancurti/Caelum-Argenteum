class Troop985Camera : Actor
{
    Default { +NOGRAVITY +NOINTERACTION +NOBLOCKMAP }
    States { Spawn: TNT1 A -1; Stop; }
}

class Troop985Probe : StaticEventHandler
{
    int Age;
    private Troop985Camera View;
    private Actor Chosen;
    void PlaceView(int mode)
    {
        let user = players[0].mo;
        if (View == null) View = Troop985Camera(Actor.Spawn("Troop985Camera", user.Pos, NO_REPLACE));
        int gate = 3;
        double yaw = CaelumBarracasFrontData.GateOutward(gate);
        vector3 pos = CaelumBarracasFrontData.GatePoint(gate) -
            (Cos(yaw), Sin(yaw), 0) * CaelumPortData.ROUTE_RADIUS * 2;
        if (mode == 2)
        {
            let it = ThinkerIterator.Create("CaelumPortDefender");
            if (Chosen == null) Chosen = Actor(it.Next());
            if (Chosen != null)
            {
                // A camera at a defender's eye has a valid floor position in the exact common checkpoint.
                pos = Chosen.Pos;
                let originSector = level.PointInSector(pos.XY);
                for (int d=0;d<8;d++)
                {
                    vector2 point = pos.XY + 64*(Cos(d*45),Sin(d*45));
                    if (level.PointInSector(point) != originSector) continue;
                    pos.X=point.X; pos.Y=point.Y; break;
                }
                View.SetOrigin((pos.X,pos.Y,originSector.floorplane.ZatPoint(pos.XY) + user.player.viewheight),false);
                int best = -1;
                for (int d = 0; d < 8; d++)
                {
                    int n = Nearby(pos.XY, d * 45);
                    if (n > best) { best = n; yaw = d * 45; }
                }
            }
        }
        let sec = level.PointInSector(pos.XY);
        pos.Z = sec.floorplane.ZatPoint(pos.XY) + user.player.viewheight;
        View.SetOrigin(pos, false);
        View.Angle = yaw;
        View.Pitch = mode == 1 ? 89 : 0;
        players[0].camera = View;
    }
    int Nearby(vector2 pos, double yaw)
    {
        let it = ThinkerIterator.Create("CaelumPortDefender");
        let check = Actor(it.Next());
        int count = 0;
        while (check != null)
        {
            vector2 v = check.Pos.XY - pos;
            double dist = v.Length();
            if (dist > 16 && dist < 1600 && (v.X*Cos(yaw) + v.Y*Sin(yaw)) > dist*Cos(45) && View.CheckSight(check))
                count++;
            check = Actor(it.Next());
        }
        return count;
    }
    void Mark(int index, bool start)
    {
        let p = CaelumPopulationState.Get();
        let port = CaelumPortSiege.Get();
        int a = 0, d = 0, machines = 0, hp = 0, visible = 0;
        double sx = 0, sy = 0;
        if (port != null)
        {
            for (int i = 0; i < port.Attackers.Size(); i++)
            {
                let e = port.Attackers[i];
                if (e == null || e.Exited || e.Body == null || e.Body.health <= 0 || !e.Body.bShootable) continue;
                a++; sx += e.Body.Pos.X; sy += e.Body.Pos.Y; hp += e.Body.health;
            }
            for (int i = 0; i < port.Defenders.Size(); i++)
            {
                let body = port.Defenders[i];
                if (body == null || body.health <= 0 || !body.bShootable) continue;
                d++; sx += body.Pos.X; sy += body.Pos.Y; hp += body.health;
                vector2 v = body.Pos.XY-View.Pos.XY;
                double dist = v.Length();
                if (View.Pitch == 0 && dist > 16 && dist < 1600 &&
                    (v.X*Cos(View.Angle)+v.Y*Sin(View.Angle)) > dist*Cos(45) && View.CheckSight(body))
                    visible++;
            }
            for (int i=0;i<port.Machines.Size();i++) if(port.Machines[i]!=null && port.Machines[i].health>0) machines++;
        }
        Console.Printf("T985 %d %d %d %.3f %d %d %d %d %d %.2f %.2f %d %d %.2f %.2f %.2f %.2f %.2f", index,start,level.time,MSTimeF(),p==null?0:p.LivingCombatants,a,d,machines,hp,sx,sy,visible,players[0].camera==View,View.Pos.X,View.Pos.Y,View.Pos.Z,View.Angle,View.Pitch);
    }
    override void WorldLoaded(WorldEvent e) { Age=0; View=null; Chosen=null; }
    override void WorldTick()
    {
        Age++;
        int span = SAMPLE_TICS + 35;
        if (Age < BEGIN_TIC-35) return;
        int index = (Age-(BEGIN_TIC-35))/Span;
        int step = (Age-(BEGIN_TIC-35))%Span;
        if (index >= VIEW_COUNT) return;
        static const int views[] = { VIEW_ORDER };
        if (step == 0) PlaceView(views[index]);
        if (step == 35) Mark(views[index],true);
        if (step == Span-1) Mark(views[index],false);
    }
}
