version "4.14.2"
class CA988WaterLens : Actor
{
    Default { CameraHeight 0; Height 1; +NOINTERACTION +NOGRAVITY }
    States { Spawn: TNT1 A -1; Stop; }
}
class CA988WaterObserver : EventHandler
{
    CaelumWildCaiman subject;
    Actor eye;
    int stamp;
    override void RenderOverlay(RenderEvent event)
    {
        if(!stamp || players[consoleplayer].camera!=eye)return;
        Screen.Dim(0xFF00FF,1,0,0,8,12);
        for(int bit=0;bit<8;bit++) Screen.Dim((stamp & (1<<bit))?0xFFFFFF:0,1,8+bit*8,0,8,12);
    }
    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name!="ca988water")return;
        if(!subject)
        {
            subject=CaelumWildCaiman(ThinkerIterator.Create('CaelumWildCaiman').Next());
            if(!subject){Console.Printf("CA988_WATER_FAIL missing caiman");return;}
            subject.ChangeStatNum(Thinker.STAT_STATIC);
        }
        bool wet;
        double normalZ;
        [wet,normalZ]=subject.SurfaceAt(subject.Pos.XY);
        int pose=e.Args[0],view=e.Args[1];
        State actual=subject.SpawnState;
        if(pose)actual=actual.NextState.NextState;
        subject.SetState(actual,true);
        subject.tics=8;
        if(!wet || abs(normalZ-subject.pos.z)>.05 || subject.WaterLevel<=0 || subject.frame!=(pose?2:0))
        {Console.Printf("CA988_WATER_FAIL z=%f surfacehome=%f",subject.pos.z,normalZ);return;}
        double surface=normalZ+subject.height/2;
        double distance=view==2?84:35;
        double azimuth=subject.Angle+(view==2?-64:-90);
        double pitch=view==0?18:view==1?0:23;
        double x=view==2?0:28;
        double z=view==1?4:view==2?8:10;
        vector3 target=subject.Pos+(cos(subject.Angle)*x,sin(subject.Angle)*x,z);
        vector3 at=target+(cos(azimuth)*cos(pitch)*distance,sin(azimuth)*cos(pitch)*distance,sin(pitch)*distance);
        if(!eye)eye=Actor.Spawn('CA988WaterLens',at,NO_REPLACE);
        eye.SetOrigin(at,false);
        eye.Angle=azimuth+180;eye.Pitch=pitch;players[e.Player].camera=eye;
        stamp=1+pose*3+view;
        Console.Printf("CA988_WATER %d %d %d %d %.2f %.2f %.2f %.2f %.2f %.2f",pose,view,subject.frame,subject.WaterLevel,subject.pos.x,subject.pos.y,subject.pos.z,surface,eye.pos.z,surface-subject.pos.z);
    }
}
