version "4.14.2"
class CA988Lens : Actor
{
    Default { CameraHeight 0; Height 1; +NOINTERACTION +NOGRAVITY }
    States { Spawn: TNT1 A -1; Stop; }
}
class CA988Observer : EventHandler
{
    Actor eye, subject;
    int identifier, pose, view, stamp;
    override void RenderOverlay(RenderEvent event)
    {
        if(!stamp || players[consoleplayer].camera!=eye) return;
        Screen.Dim(0xFF00FF,1,0,0,8,12);
        for(int bit=0;bit<8;bit++) Screen.Dim((stamp & (1<<bit))?0xFFFFFF:0,1,8+bit*8,0,8,12);
    }
    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name!="ca988view" && e.Name!="ca988resume") return;
        identifier=e.Args[0];
        subject=ActorIterator.Create(300+identifier).Next();
        if(!subject) {Console.Printf("CA988_FAIL missing %d",identifier);return;}
        State closed=subject.FindState('JawClosed');
        State opened=subject.FindState('JawOpen');
        if(e.Name=="ca988resume")
        {
            bool runs=subject.CurState!=closed && subject.CurState!=opened && subject.tics>=0;
            Console.Printf("CA988_RESUME %d %d",identifier,runs);stamp=0;return;
        }
        pose=e.Args[1];view=e.Args[2];
        State wanted=pose?opened:closed;
        if(subject.CurState!=wanted || subject.tics!=-1 || subject.angle!=0)
        {
            Console.Printf("CA988_FAIL pose=%d view=%d animal=%d tics=%d yaw=%f",pose,view,identifier,subject.tics,subject.angle);return;
        }
        FRAMING_ARRAYS
        bool wide=view>=3;
        double targetX=wide?bx[identifier]:hx[identifier];
        double targetZ=wide?bz[identifier]:hz[identifier];
        double distance=wide?bd[identifier]:hd[identifier];
        double targetY=0;
        if(view==3)distance*=.58;
        if(view==4)distance*=.76;
        if(view==5)distance*=.51;
        if(view>=6){targetX=view==6?13:-12;targetY=-14;targetZ=1.6;distance=23;}
        double azimuth=(view==0 || view==3)?270:view==1?322:view==5?289:view>=6?272:0;
        double elevation=view>=6?68:view==5?52:(view==4 && identifier==8)?12:0;
        if(!eye) eye=Actor.Spawn('CA988Lens',subject.Pos,NO_REPLACE);
        players[e.Player].mo.SetOrigin((0,-1100,0),false);
        vector3 target=subject.Pos+(targetX,targetY,targetZ);
        eye.SetOrigin(target+(cos(azimuth)*cos(elevation)*distance,sin(azimuth)*cos(elevation)*distance,sin(elevation)*distance),false);
        eye.Angle=azimuth+180;eye.Pitch=elevation;players[e.Player].camera=eye;
        stamp=1+((identifier-1)*2+pose)*8+view;
        Console.Printf("CA988_VIEW %d %d %d %s %d %d",identifier,pose,view,subject.GetClassName(),subject.frame,stamp);
    }
}
