class Atlas937Cooperative : EventHandler
{
    int Age;
    override void WorldTick()
    {
        Age++;
        if(level.MapName=="CAAT06" && Age==35)
        {
            if(playeringame[0] && playeringame[1] && players[0].mo.Distance2D(players[1].mo)>0)
                Console.Printf("ATLAS937 COOP ARRIVED both");
            return;
        }
        if(level.MapName!="CAAT05" || !playeringame[0] || !playeringame[1])return;
        let host=CaelumPlayer(players[0].mo);let guest=CaelumPlayer(players[1].mo);
        if(Age==120)
        {
            for(int i=0;i<2;i++)
            {
                let user=CaelumPlayer(players[i].mo);
                user.SessionIdentityPending=false;user.ProfileDeparted=false;user.CharacterCreationComplete=true;user.CreationWizardOpen=false;
                user.player.cheats &= ~CF_TOTALLYFROZEN;
                let record=user.GetPersistentCharacterState(true);record.ProfileCommitted=true;
            }
            let gate=CaelumAtlasPassage(ActorIterator.Create(32501,"CaelumAtlasPassage").Next());
            if(gate==null || !Atlas937Sites.Use(host,gate)){Console.Printf("ATLAS937 COOP FAIL proposal");return;}
            let v=CaelumCooperativeTravel.View(host);
            if(v==null || v.Mask!=3 || !v.Request(host,CaelumCooperativeTravel.ACCEPT,v.Serial) || v.Committed || !v.Opened)
            {Console.Printf("ATLAS937 COOP FAIL unanimity");return;}
            Console.Printf("ATLAS937 COOP HELD one of two");
        }
        if(Age==150)
        {
            let v=CaelumCooperativeTravel.View(guest);
            if(v==null || !v.Request(guest,CaelumCooperativeTravel.ACCEPT,v.Serial)){Console.Printf("ATLAS937 COOP FAIL guest");return;}
            Console.Printf("ATLAS937 COOP ACCEPT both");
        }
    }
}
