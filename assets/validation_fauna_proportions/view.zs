version "4.14.2"
class AnatomyPortraitLens : Actor
{
    Default { +NOINTERACTION +NOGRAVITY CameraHeight 0; Height 1; }
    States {Spawn: TNT1 A -1; Stop;}
}
class AnatomyPortraitGuide : EventHandler
{
    Actor eye, live;
    int stamp;
    override void RenderOverlay(RenderEvent event)
    {
        if(!stamp || players[consoleplayer].Camera!=eye) return;
        Screen.Dim(0xFF00FF,1,0,0,8,12);
        for(int bit=0;bit<8;bit++) Screen.Dim((stamp&(1<<bit))?0xFFFFFF:0,1,8+bit*8,0,8,12);
    }
    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name!="anatomy_portrait")return;
        int station=e.Args[0], view=e.Args[1], pose=e.Args[2];
        let subject=ActorIterator.Create(300+station).Next();
        if(!subject || subject.CurState!=subject.FindState('JawClosed') || subject.tics!=-1 || subject.Angle!=0)
        {Console.Printf("PORTRAIT_FAIL station=%d view=%d",station,view);return;}
        for(int i=1;i<=12;i++)
        {
            let neighbor=ActorIterator.Create(300+i).Next();
            if(neighbor)neighbor.bInvisible=pose || i!=station;
        }
        if(live){live.Destroy();live=null;}
        if(pose)
        {
            name kind=station==7?'CaelumWildManedWolf':station==10?'CaelumWildPuma':'CaelumWildJaguar';
            name bank=station==7?'AGWZ':station==10?'APUM':'AJAG';
            live=Actor.Spawn(kind,subject.Pos,NO_REPLACE);
            if(!live){Console.Printf("PORTRAIT_FAIL real actor");return;}
            live.ChangeStatNum(Thinker.STAT_STATIC);live.Angle=0;
            State key=pose==3?live.SpawnState:live.FindState('Walk');
            int offset=pose==2?6:2;
            for(int j=0;j<offset;j++)key=key.NextState;
            live.SetState(key,true);live.tics=pose==3?8:3;
            if(live.sprite!=Actor.GetSpriteIndex(bank) || live.frame!=(pose==1?6:pose==2?10:2))
            {Console.Printf("PORTRAIT_FAIL real frame");return;}
            subject=live;
        }
        players[e.Player].mo.SetOrigin((0,-1100,0),false);
        TABLE
        int k=(station*7+view)*5;
        double x=shots[k], z=shots[k+1], distance=shots[k+2], azimuth=shots[k+3], elevation=shots[k+4];
        vector3 target=subject.Pos+(x,0,z);
        vector3 origin=target+(cos(azimuth)*cos(elevation)*distance,sin(azimuth)*cos(elevation)*distance,sin(elevation)*distance);
        if(!eye)eye=Actor.Spawn('AnatomyPortraitLens',origin,NO_REPLACE);
        eye.SetOrigin(origin,false);eye.Angle=azimuth+180;eye.Pitch=elevation;
        eye.ClearInterpolation();players[e.Player].camera=eye;
        if(pose)
        {
            stamp=130+(station-7)*12+(pose-1)*3+view;
            Console.Printf("STRIDE %d %d %d %d %s %d %.5f %.5f %.5f %.3f %.3f",station,view,pose,stamp,subject.GetClassName(),subject.frame,
                          eye.Pos.X-subject.Pos.X,eye.Pos.Y-subject.Pos.Y,eye.Pos.Z-subject.Pos.Z,eye.Angle,eye.Pitch);
            return;
        }
        stamp=1+station*7+view;
        Console.Printf("PORTRAIT %d %d %d %s %d %.5f %.5f %.5f %.3f %.3f",station,view,stamp,subject.GetClassName(),subject.frame,
                      eye.Pos.X-subject.Pos.X,eye.Pos.Y-subject.Pos.Y,eye.Pos.Z-subject.Pos.Z,eye.Angle,eye.Pitch);
    }
}
