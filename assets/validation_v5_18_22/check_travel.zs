class Atlas937TravelCheck : EventHandler
{
    static void Result(bool good,String note)
    {Console.Printf("ATLAS937 TRAVEL %s %s %s",level.MapName,good?"PASS":"FAIL",note);}
    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name!="atlas_go" && e.Name!="atlas_eligible" && e.Name!="atlas_core" && e.Name!="atlas_board")return;
        let user=CaelumPlayer(players[e.Player].mo);if(user==null){Result(false,"player");return;}
        if(e.Name=="atlas_eligible")
        {
            let record=user.GetPersistentCharacterState(false);
            if(record==null){Result(false,"record");return;}
            for(int i=0;i<78;i++)record.TarotOwned[i]=false;
            int faction=CaelumCampaignFinaleData.Faction(0);
            record.FactionReputation[faction]=CaelumCampaignFinaleData.MINIMUM_REPUTATION;
            Result(CaelumCampaignEligibility.EligibleParticipantMask()==0,"reputation alone");
            for(int i=0;i<78;i++)record.TarotOwned[i]=true;
            record.FactionReputation[faction]=0;
            Result(CaelumCampaignEligibility.EligibleParticipantMask()==0,"Tarot alone");
            record.FactionReputation[faction]=CaelumCampaignFinaleData.MINIMUM_REPUTATION;
            Result(CaelumCampaignEligibility.EligibleParticipantMask()!=0,"same participant meets both");
            return;
        }
        if(e.Name=="atlas_core")
        {
            let exit=CaelumAtlasPassage(ActorIterator.Create(32510,"CaelumAtlasPassage").Next());
            Result(exit!=null && user.Distance2D(exit)<=128,"extension within reach of existing start");
            if(exit!=null)Result(Atlas937Sites.Use(user,exit),"core to extension");return;
        }
        int id=32500+e.Args[0];
        let gate=CaelumAtlasPassage(ActorIterator.Create(id,"CaelumAtlasPassage").Next());
        if(gate==null){Result(false,"passage absent");return;}
        bool moved=Atlas937Sites.Use(user,gate);
        Result(e.Name=="atlas_board"?!moved:moved,gate.TargetName());
    }
}
