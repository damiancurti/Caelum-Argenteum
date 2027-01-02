// Escena descartable para inspeccionar los estados reales del modelo de campaña.
class CA1197Proof : EventHandler
{
    Actor lens;
    CaelumAutomatonModelBody machine;
    int held;
    override void ConsoleProcess(ConsoleEvent e)
    {
        if(e.Name=="forge_close")while(Menu.GetCurrentMenu()!=null)Menu.GetCurrentMenu().Close();
    }
    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name!="forge")return;
        let u=CaelumPlayer(players[0].mo);
        if(u==null)return;
        if(lens==null)
        {
            u.CharacterCreationComplete=true;
            u.CreationWizardOpen=false;
            u.bInvulnerable=true;
            u.bNotarget=true;
            u.player.cheats|=CF_TOTALLYFROZEN;
            let hud=CaelumHUDOverlay(EventHandler.Find("CaelumHUDOverlay"));
            if(hud!=null)hud.HUDFont=null;
            u.SetOrigin((360,0,0),false);
            lens=Actor.Spawn("MapSpot",(112,0,47),NO_REPLACE);
            lens.bNoGravity=true;
            lens.Angle=180;
            u.player.camera=lens;
            let body=CaelumTarotAutomaton(Actor.Spawn("CaelumTarotAutomaton",(0,0,0),NO_REPLACE));
            body.Prepare();
            Console.Printf("EQUIPPED right=%d left=%d dormant=%d",body.Mace.Equipped,
                body.Shield.Equipped && body.Shield.ShieldType==CaelumConstants.SHIELD_TYPE_TOWER,body.VisualPose);
            body.SetOrigin((360,200,0),false);
            machine=CaelumAutomatonModelBody(Actor.Spawn("CaelumAutomatonModelBody",(0,0,0),NO_REPLACE));
        }
        held=e.Args[0];
        machine.Angle=e.Args[1];
        lens.SetOrigin((e.Args[2],0,held==19?25:47),false);
        String label=String.Format("F%d",held);
        machine.SetState(machine.FindStateByString(label));
        Console.Printf("FORGE frame=%d actual=%d",held,machine.frame);
    }
    override void WorldTick()
    {
        if(machine!=null)machine.SetState(machine.FindStateByString(String.Format("F%d",held)));
    }
}
