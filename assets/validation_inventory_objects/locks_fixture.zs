class Inventory1013Eye : Actor { Default { +NOGRAVITY +NOINTERACTION CameraHeight 0; } }

class Inventory1013 : EventHandler
{
    /*LOCKS_TEST*/
    override void UiTick()
    {
        if(Menu.GetCurrentMenu()!=null && !(Menu.GetCurrentMenu() is 'CaelumLiveMenu'))Menu.GetCurrentMenu().Close();
    }
    override void WorldTick()
    {
        let user=CaelumPlayer(players[0].mo);
        if(user!=null && level.time==1)
        {
            user.InitializeDirectMapCharacter();user.CharacterCreationComplete=true;user.CreationWizardOpen=false;
            user.bINVULNERABLE=true;user.bNOTARGET=true;
        }
    }
    override void NetworkProcess(ConsoleEvent e)
    {
        let user=CaelumPlayer(players[e.Player].mo);
        if(user==null)return;
        if(e.Name=='art1013_ready')Console.Printf("ART1013 READY");
        if(e.Name=='art1013_locks')SeedLockWorld(user);
        if(e.Name=='art1013_lock_check')VerifyLockWorld(user,e.Args[0] != 0);
        if(e.Name=='art1013_show')ShowLock(user,e.Args[0]);
    }
}
