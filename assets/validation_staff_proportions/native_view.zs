version "4.14.2"
class StaffScaleCamera : StaticEventHandler
{
    int shot;
    bool ready, logged;
    override void NetworkProcess(ConsoleEvent event)
    {
        if(event.Name!='staff_photo')return;
        shot=event.Args[0]; ready=false; logged=false;
    }
    override void WorldTick()
    {
        if(!shot || level.MapName!="VESTIDOR")return;
        let room=FittingRoom(StaticEventHandler.Find('FittingRoom'));
        let p=CaelumPlayer(players[0].mo);
        bool moving=shot>=1000;
        int code=(shot%1000)/2-1,ground=code%2,tier=1+(code/2)%3;
        static const int types[]={3,1,21,18};
        int kind=types[code/6];
        bool blank=(shot%2)!=0;
        if(!room || !p || !p.WeaponModel || !room.hideHUD || room.form || room.combination ||
            int(room.onFloor)!=ground || !p.WeaponModel.Equipped || p.WeaponModel.WeaponType!=kind ||
            p.WeaponModel.Tier!=tier || p.WornVisualKeys[0]!=1+kind*3+(tier-1)){ready=false;return;}
        if(moving)
        {
            CaelumPlayerActionMotion.Begin(p,CaelumPlayerActionMotion.REACH);
            p.VisualGestureStart=level.time-17;
            p.SetState(p.SpawnState);
            p.UpdateWorldCarbineVisual();
            if(!p.VisualActionBank || CaelumPlayerActionMotion.Sample(p)!=7){ready=false;return;}
        }
        if(!ground)
        {
            double h=CaelumAppearanceRegistry.StandingHeight(0,false)*p.Scale.Y;
            double radius=h*1.67;
            room.eye.SetOrigin(p.Pos+(cos(202)*radius,sin(202)*radius,h*.46),false);
            room.eye.Angle=22;room.eye.Pitch=0;
        }
        if(ground)
        {
            if(!room.groundItem || room.groundItem.PreviewItemType()!=kind || room.groundItem.WorldFinishTier()!=tier){ready=false;return;}
            room.groundItem.bInvisible=blank;
            // Lateral a la pieza, con distancia y altura fijas incluso al variar su escala.
            room.eye.SetOrigin(room.groundItem.Pos+(150,0,32),false);
            room.eye.Angle=180;room.eye.Pitch=0;
        }
        else if(blank)
        {
            p.A_ChangeModel('None',7,"models/caelum/players/gear",'w0_1.md3',7,"models/caelum/players/gear",'w0_1.png',CMDL_HIDEMODEL);
        }
        else if(!logged)CaelumWornEquipment.Sync(p,true);
        if(!logged)Console.Printf("STAFF_PHOTO %d %d %d %d %d %d",shot,kind,tier,ground,blank,p.WornVisualKeys[0]);
        logged=true;ready=true;
    }
    override void RenderOverlay(RenderEvent e)
    {
        if(!ready)return;
        Screen.Dim(0xFF00FF,1,0,0,8,12);
        for(int i=0;i<15;i++)Screen.Dim((shot & (1<<i))?0xFFFFFF:0,1,8+i*8,0,8,12);
    }
}
