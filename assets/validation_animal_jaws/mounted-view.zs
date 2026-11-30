class CampaignJawLens : Actor
{
    Default { CameraHeight 0; Height 1; +NOINTERACTION +NOGRAVITY }
    States { Spawn: TNT1 A -1; Stop; }
}
class RestoredHorseView : StaticEventHandler
{
    CaelumRidingHorse horse;
    Actor lens;
    override void NetworkProcess(ConsoleEvent e)
    {
        if (e.Name != "rig988_profile") return;
        let it = ThinkerIterator.Create("CaelumRidingHorse");
        horse = CaelumRidingHorse(it.Next());
        if (!horse || it.Next() != null) return;
        vector3 nose = horse.Pos + (cos(horse.angle)*31, sin(horse.angle)*31, 44.167);
        lens = Actor.Spawn("CampaignJawLens", nose, NO_REPLACE);
        lens.SetOrigin(nose + (cos(horse.angle-90)*35,sin(horse.angle-90)*35,0), false);
        lens.angle = horse.angle+90;
        players[e.Player].camera = lens;
        Console.Printf("RIG988_PROFILE %s %.2f %.2f %.2f", level.MapName, lens.Pos.X, lens.Pos.Y, lens.Pos.Z);
    }
    override void RenderOverlay(RenderEvent e)
    {
        if (horse == null || lens == null || players[consoleplayer].camera != lens) return;
        int code = 1 + horse.frame*16 + (9 - horse.tics);
        Screen.Dim(0xFF00FF, 1, 0, 0, 8, 12);
        for (int bit = 0; bit < 8; bit++)
            Screen.Dim((code & (1 << bit)) ? 0xFFFFFF : 0, 1, 8+bit*8, 0, 8, 12);
    }
}
