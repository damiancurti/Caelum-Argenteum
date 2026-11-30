version "4.14.2"
class ArmourCoverageCamera : StaticEventHandler
{
    int shot,beat;
    bool logged,ready;
    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name=='armour_beat'){beat=1+Clamp(e.Args[0],0,8);logged=false;ready=false;return;}
        if(e.Name!='armour_photo')return;
        beat=0;
        shot=e.Args[0];logged=false;ready=false;
        let room=FittingRoom(StaticEventHandler.Find('FittingRoom'));
        if(!room)return;
        int code=(shot%1000)-1;
        room.form=code/60;room.onFloor=false;room.seated=false;room.still=true;
        room.hideHUD=true;room.combination=false;room.SelectItem(0);
    }
    override void WorldTick()
    {
        if(!shot || level.MapName!="VESTIDOR")return;
        let room=FittingRoom(StaticEventHandler.Find('FittingRoom'));
        let p=CaelumPlayer(players[0].mo);
        int code=(shot%1000)-1, form=code/60, group=(code/12)%5, kind=(code/3)%4, pose=code%3;
        if(!room || !room.eye || !p || !p.CharacterProfile || !p.ArmorModel)return;
        let look=p.CharacterProfile;
        if(CaelumAppearance.Identity(look.Race,look.Sex,look.BeastForm)!=form){ready=false;return;}
        for(int i=0;i<4;i++)
        {
            bool fitted=i>0 && (group==3 || group==i-1);
            int actualKind=shot>=1000?(kind+i-1)%4:kind;
            p.ArmorModel.ArmorType[i]=fitted?actualKind:CaelumConstants.ARMOR_TYPE_BASE_CLOTHING;
            p.ArmorModel.Tier[i]=1;
        }
        bool running=beat>0 && beat<=4;
        bool hasGesture=!running && (pose==2 || beat>=5);
        int sample=beat>=5?beat-5:2;
        if(hasGesture)
        {
            CaelumPlayerActionMotion.Begin(p,CaelumPlayerActionMotion.REACH);
            p.VisualGestureStart=level.time-(beat>=5?3+sample*6:17);
        }
        else p.VisualGestureDuration=0;
        State position=pose==1?p.FindState('RestSeated'):p.SpawnState;
        if(running)
        {
            p.SetOrigin((0,0,0),false);p.Vel=(0,-.39,0);
            position=p.FindState('Run');
            for(int i=1;i<beat;i++)position=position.NextState;
        }
        p.SetState(position);
        p.UpdateWorldCarbineVisual();
        static const int strides[]={4,5,29,30};
        int expectedPose=running?strides[beat-1]:pose==1?16:0;
        if(p.VisualActionBank!=hasGesture || (hasGesture && CaelumPlayerActionMotion.Sample(p)!=5+sample) ||
           (!hasGesture && p.AppearancePose!=expectedPose)){ready=false;return;}
        for(int i=0;i<3;i++)
            if(p.WornVisualKeys[3+i]!=((group==3 || group==i)?(shot>=1000?(kind+i)%4:kind)+1:-1)){ready=false;return;}
        if(p.WornVisualKeys[0]>0 || p.WornVisualKeys[1]>0 || p.WornVisualKeys[2]>0){ready=false;return;}
        double h=CaelumAppearanceRegistry.StandingHeight(form,false)*p.Scale.Y;
        double direction=pose==1?218:pose==2?230:288;
        double radius=h*(pose==1?1.39:1.22);
        double target=h*(pose==1?.23:.47);
        room.eye.SetOrigin(p.Pos+(cos(direction)*radius,sin(direction)*radius,target),false);
        room.eye.Angle=direction+180;room.eye.Pitch=0;room.eye.Prev=room.eye.Pos;
        ready=true;
        if(!logged)Console.Printf("ARMOUR_PHOTO %d %d %d %d %d %d %d %d %d %d",shot,form,group,kind,pose,p.AppearancePose,int(p.VisualActionBank),p.WornVisualKeys[3],p.WornVisualKeys[4],p.WornVisualKeys[5]);
        if(!logged && beat)Console.Printf("ARMOUR_MOTION %d %d %d %d %d",3000+shot*9+beat,shot,beat,p.AppearancePose,CaelumPlayerActionMotion.Sample(p));
        logged=true;
    }
    override void RenderOverlay(RenderEvent e)
    {
        if(!ready || !e.Camera || !(e.Camera is 'FittingEye'))return;
        if(abs(e.ViewPos.X-e.Camera.Pos.X)>.05 || abs(e.ViewPos.Y-e.Camera.Pos.Y)>.05 ||
            abs(e.ViewPos.Z-e.Camera.Pos.Z-8)>.05)return;
        if(cos(e.ViewAngle-e.Camera.Angle)<.99999 || abs(e.ViewPitch-e.Camera.Pitch)>.06)return;
        if(beat>0 && beat<=4)
        {
            let p=CaelumPlayer(players[0].mo);
            static const int stride[]={4,5,29,30};
            if(!p || p.AppearancePose!=stride[beat-1])return;
        }
        Screen.Dim(0xFF00FF,1,0,0,8,12);
        int stamp=beat?3000+shot*9+beat:shot;
        for(int i=0;i<15;i++)Screen.Dim((stamp & (1<<i))?0xFFFFFF:0,1,8+i*8,0,8,12);
    }
}
