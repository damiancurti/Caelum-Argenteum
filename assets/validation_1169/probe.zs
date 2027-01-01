class CAStudy1169 : Actor
{
    Default { Height 70; Radius 18; Scale 0.409091; +NOGRAVITY +NOINTERACTION }
    States { Spawn: QD69 A -1; Stop; }
}

class CAProbe1169 : EventHandler
{
    Actor subject, lens;
    override void ConsoleProcess(ConsoleEvent e)
    {
        if(e.Name=='study_close')while(Menu.GetCurrentMenu()!=null)Menu.GetCurrentMenu().Close();
    }
    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name!='study_shot')return;
        let u=CaelumPlayer(players[0].mo);
        if(u==null)return;
        if(subject==null)
        {
            u.CharacterCreationComplete=true;
            u.CreationWizardOpen=false;
            u.bInvulnerable=true;
            u.bNotarget=true;
            u.CurrentHunger=u.CurrentThirst=u.CurrentSleep=u.CurrentLucidity=100;
            u.PersistCharacterState();
            u.player.cheats|=CF_TOTALLYFROZEN;
            let hud=CaelumHUDOverlay(EventHandler.Find("CaelumHUDOverlay"));
            if(hud!=null)hud.HUDFont=null;
            Vector3 mark=u.Pos;
            if(level.MapName=="MAP03")mark.Y+=244;
            subject=Actor.Spawn("CAStudy1169",mark,NO_REPLACE);
            lens=Actor.Spawn("MapSpot",u.Pos+(0,0,42),NO_REPLACE);
            lens.bNoGravity=true;
            u.SetOrigin(u.Pos-(0,315,0),false);
        }
        u.player.camera=lens;
        double a=e.Args[2];
        lens.SetOrigin(subject.Pos+(e.Args[1]*cos(a),e.Args[1]*sin(a),e.Args[1]<80 ? 61 : 35),false);
        lens.Angle=a+180;
        subject.Angle=a-e.Args[0];
        Console.Printf("STUDY1169 %s %d %d %d",level.MapName,e.Args[0],e.Args[1],e.Args[2]);
    }
}
