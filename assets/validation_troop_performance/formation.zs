class Troop985FixedCamera : Actor
{
    Default { +NOGRAVITY +NOINTERACTION +NOBLOCKMAP }
    States { Spawn: TNT1 A -1; Stop; }
}
class Troop985Probe : StaticEventHandler
{
    int Age;
    Array<CaelumPortDefender> Guard;
    Troop985FixedCamera View;
    override void NetworkProcess(ConsoleEvent event)
    {
        if (event.Name=="hide985")
            for(int i=0;i<Guard.Size();i++) Guard[i].bInvisible=true;
    }
    override void WorldTick()
    {
        Age++;
        if(Age==10)
        {
            View=Troop985FixedCamera(Actor.Spawn("Troop985FixedCamera",(0,-920,248),NO_REPLACE));
            View.Angle=90; View.Pitch=0;
            players[0].camera=View;
            for(int row=0;row<8;row++) for(int col=0;col<8;col++)
            {
                double x=(col-3.5)*84+(row%2==0?-18:18);
                double y=-205+row*90;
                let body=CaelumPortDefender(Actor.Spawn("CaelumPortDefender",(x,y,row*84),NO_REPLACE));
                if(body==null) continue;
                body.HomeIdentity=row*8+col;
                body.HomeRevision=1;
                body.WardrobeRevision=0;
                body.SetStateLabel("Spawn");
                body.Angle=270;
                body.ApplyWardrobe();
                body.tics=-1;
                body.PostBeginPlay();
                body.A_ChangeLinkFlags(0,0);
                body.bInvisible=false;
                body.ApplyWardrobe();
                Guard.Push(body);
            }
        }
        if(Age==BEGIN_TIC || Age==BEGIN_TIC+SAMPLE_TICS-1)
        {
            int hp=0, visible=0; double sx=0,sy=0;
            int faces[4]; int bad=0;
            for(int i=0;i<Guard.Size();i++)
            {
                let b=Guard[i];
                hp+=b.health; sx+=b.Pos.X; sy+=b.Pos.Y;
                if(View.CheckSight(b))visible++;
                faces[b.WardrobeFace%4]++;
                if (i==0) Console.Printf("F985 sample bank=%d frame=%d h=%.1f scale=%.3f visible=%d sector=%d alpha=%.2f",b.sprite,b.frame,b.Height,b.Scale.X,!b.bInvisible,!b.bNoSector,b.alpha);
                if(!b.WardrobeApplied || b.bInvisible || b.bNoSector || b.Scale.X<=0 || Abs(b.Pos.Z-b.FloorZ)>1 || b.Angle!=270 || b.tics!=-1)bad++;
            }
            Console.Printf("F985 count=%d faces=%d/%d/%d/%d visible=%d invalid=%d",
                Guard.Size(),faces[0],faces[1],faces[2],faces[3],visible,bad);
            Console.Printf("T985 3 %d %d %.3f %d 0 %d 0 %d %.2f %.2f %d %d %.2f %.2f %.2f %.2f %.2f",
                Age==BEGIN_TIC,level.time,MSTimeF(),Guard.Size()+1,Guard.Size(),hp,sx,sy,visible,
                players[0].camera==View,View.Pos.X,View.Pos.Y,View.Pos.Z,View.Angle,View.Pitch);
        }
    }
}
