// Sólo en el paquete de diagnóstico. La colisión se comprueba en cada paso.
class Atlas937Walk : EventHandler
{
    int Step, Moves, Crossings, Sheet;
    bool Done;
    override void WorldTick()
    {
        let user=CaelumPlayer(players[0].mo);if(Done || level.time<8 || user==null)return;
        let journal=CaelumAtlasSite.Journal();
        if(journal==null){Done=true;Console.Printf("ATLAS937 FAIL %s missing journal",level.MapName);return;}
        Sheet=journal.args[0];
        user.bInvulnerable=true;user.Vel=(0,0,0);
        for(int budget=0;budget<600;budget++)
        {
            if(Step>=Atlas937Route.Count(Sheet))
            {
                Done=true;
                Console.Printf("ATLAS937 WALK %s moves=%d crossings=%d",level.MapName,Moves,Crossings);
                return;
            }
            vector3 goal=Atlas937Route.Point(Sheet,Step);
            vector2 d=goal.XY-user.Pos.XY;double distance=d.Length();
            if(distance<0.25)
            {
                if(goal.Z==1)Crossings++;
                Step++;continue;
            }
            user.angle=VectorAngle(d.X,d.Y);
            if(!user.TryMove(user.Pos.XY+d*Min(12.,distance)/distance,true))
            {
                Console.Printf("ATLAS937 FAIL %s point=%d moves=%d from=(%.1f,%.1f,%.1f) to=(%.1f,%.1f) blocked=%s",level.MapName,Step,Moves,user.Pos.X,user.Pos.Y,user.Pos.Z,goal.X,goal.Y,user.BlockingMobj!=null?user.BlockingMobj.GetClassName():'None');
                Done=true;return;
            }
            if(Abs(user.Pos.Z-user.FloorZ)>.01)user.SetOrigin((user.Pos.X,user.Pos.Y,user.FloorZ),false);
            Moves++;
        }
    }
}
