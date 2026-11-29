class CampaignJawProbe : StaticEventHandler
{
    CaelumRidingHorse mount;
    CaelumBull bull;
    CaelumGiantRat rat;
    int mode;

    override void NetworkProcess(ConsoleEvent e)
    {
        if (e.Name != "rig988_start" && e.Name != "rig988_board" && e.Name != "rig988_stop") return;
        let user = CaelumPlayer(players[e.Player].mo);
        if (user == null) return;
        if (e.Name == "rig988_stop") { mode = 0; return; }
        if (e.Name == "rig988_board")
        {
            if (mount == null) return;
            user.SetOrigin(mount.BoardingPoint, false);
            user.angle = user.AngleTo(mount);
            bool boarded = mount.Board(user);
            let travel = CaelumTransportSession.Find(user);
            bool ready = boarded && travel != null && travel.Open && travel.Source == mount;
            Console.Printf("RIG988_BOARD %d", ready);
            if (travel != null) travel.Open = false;
            return;
        }
        mode = e.Args[0];
        if (mode == 1)
        {
            let it = ThinkerIterator.Create("CaelumRidingHorse");
            mount = CaelumRidingHorse(it.Next());
            if (mount == null) return;
            Console.Printf("RIG988_MOUNT %s %d %d %.2f %.3f %.3f %.3f %.3f",
                level.MapName, int(it.Next() == null), int(mount.Parts[0] != null) + int(mount.Parts[1] != null),
                mount.Scale.X, mount.Pos.X, mount.Pos.Y, mount.Pos.Z, mount.angle);
        }
        if (mode == 2)
            bull = CaelumBull(Actor.Spawn("CaelumBull", user.Pos + (96, 0, 0), NO_REPLACE));
        if (mode == 3)
        {
            if (bull != null) { bull.Destroy(); bull = null; }
            rat = CaelumGiantRat(Actor.Spawn("CaelumGiantRat", user.Pos + (96, 0, 0), NO_REPLACE));
        }
    }

    void Observe(Actor animal, Actor body, name bank)
    {
        if (animal == null || body == null || body.CurState == null) return;
        bool visible = !body.bInvisible && body.Alpha > 0;
        bool bound = body.sprite == Actor.GetSpriteIndex(bank) && body.CurState.sprite == body.sprite;
        int sample = body.frame;
        if (body.CurState.Frame != sample) bound = false;
        if (mode == 2)
        {
            let model = CaelumBullModelBody(body);
            bound = bound && model != null && model.Master == animal && model.Pose == CaelumBullModelFrames.IDLE && model.ModelFrame == sample;
        }
        Console.Printf("RIG988_SAMPLE %d %d %d %d %d %d %d", mode, level.time, sample, body.tics,
            bound && visible, animal.health > 0, animal.target == null);
    }

    override void WorldTick()
    {
        if (mode == 1) Observe(mount, mount, 'CHRS');
        else if (mode == 2 && bull != null) Observe(bull, bull.BullModel, 'B300');
        else if (mode == 3) Observe(rat, rat, 'RJAW');
    }
}
