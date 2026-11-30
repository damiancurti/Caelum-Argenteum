// Sólo se ejecuta cuando el autor elige una visita desde el menú de pruebas.
class CaelumHabitatReview : StaticEventHandler
{
    void View(CaelumPlayer user,Vector3 focus,double yaw,double radius,double height)
    {
        for(int i=0;i<12;i++)
        {
            double direction=yaw+30*i;
            Vector3 at=focus-(Cos(direction)*radius,Sin(direction)*radius,0);
            user.SetOrigin((at.X,at.Y,focus.Z),false);user.FindFloorCeiling();
            user.SetOrigin((at.X,at.Y,user.FloorZ),false);
            user.Angle=direction;user.Pitch=-VectorAngle(radius,focus.Z+height-user.Pos.Z-user.ViewHeight);
            user.Vel=(0,0,0);
            if(user.TestMobjLocation())
            {
                FLineTraceData obstacle;
                double pitch=user.Pitch;
                if(!user.LineTrace(direction,radius-24,pitch,TRF_THRUACTORS|TRF_ABSPOSITION,
                    user.Pos.Z+user.ViewHeight,user.Pos.X,user.Pos.Y,obstacle))return;
            }
        }
    }
    override void NetworkProcess(ConsoleEvent e)
    {
        let u=CaelumPlayer(players[e.Player].mo);if(u==null)return;
        if(e.Name=="review_house" && level.MapName=="CABARRAS")
            View(u,(-14686,-9051,0),224,235,75);
        if(e.Name=="review_plant" || e.Name=="review_yerba")
        {
            let it=ThinkerIterator.Create("CaelumSourceYerbaMate");
            let plant=Actor(it.Next());
            if(plant!=null)
            {
                let trees=ThinkerIterator.Create("CaelumTreeEnvironmentProp");
                Actor tree,nearest;double best=256;
                while((tree=Actor(trees.Next()))!=null)
                {
                    if(tree is "CaelumLandSource")continue;
                    double gap=(tree.Pos.XY-plant.Pos.XY).Length();
                    if(gap<best){best=gap;nearest=tree;}
                }
                if(nearest!=null && e.Name=="review_plant")
                {
                    Vector2 towards=nearest.Pos.XY-plant.Pos.XY;
                    View(u,(nearest.Pos+plant.Pos)*.5,VectorAngle(towards.X,towards.Y)+32,Max(500,nearest.Height*2.4),nearest.Height*.50);
                }
                else View(u,plant.Pos,140,135,26);
            }
        }
        if(e.Name=="review_wild")
        {
            let it=ThinkerIterator.Create("CaelumAtlasWildlife");
            let animal=Actor(it.Next());if(animal!=null)View(u,animal.Pos,animal.Angle+100,150,animal.Height*.6);
        }
        if(e.Name=="review_siege" && level.MapName=="MAP03")
        {
            u.bInvulnerable=true;
            double yaw=CaelumBarracasFrontData.GateOutward(3);
            vector3 pos=CaelumBarracasFrontData.GatePoint(3)-(Cos(yaw),Sin(yaw),0)*CaelumPortData.ROUTE_RADIUS*2;
            u.SetOrigin(pos,false);u.FindFloorCeiling();u.SetOrigin((pos.X,pos.Y,u.FloorZ),false);u.Angle=yaw;u.Pitch=0;
            let clock=CaelumWorldClock.Get(u,true);let cal=CaelumCalendarState.Get(u,true);
            cal.EnsureCampaign(clock);cal.SetAnchor(clock,CaelumCityWorld.SiegeDay(),CaelumCityData.SIEGE_HOUR*CaelumWorldClock.TicsPerHour()-1,false);
        }
    }
}
