class Caelum953ManualSiege : EventHandler
{
    bool Started;
    override void WorldTick()
    {
        if (Started || level.MapName != "MAP03" || level.time < 35) return;
        let user = CaelumPlayer(players[0].mo);
        let port = CaelumPortSiege.Get();
        if (user == null || port == null || port.SetupRevision == 0) return;
        Started = true;
        if (port.SiegeStarted) return;
        int gate = 3;
        double yaw = CaelumBarracasFrontData.GateOutward(gate);
        vector3 point = CaelumBarracasFrontData.GatePoint(gate) - (Cos(yaw),Sin(yaw),0) * CaelumPortData.ROUTE_RADIUS * 2;
        user.SetOrigin(point,false);
        user.FindFloorCeiling();
        user.SetOrigin((point.X,point.Y,user.FloorZ),false);
        user.Angle = yaw;
        user.Pitch = 0;
        let clock = CaelumWorldClock.Get(user,true);
        let calendar = CaelumCalendarState.Get(user,true);
        calendar.EnsureCampaign(clock);
        calendar.SetAnchor(clock,CaelumCityWorld.SiegeDay(),CaelumCityData.SIEGE_HOUR*CaelumWorldClock.TicsPerHour()-1,false);
    }
}
