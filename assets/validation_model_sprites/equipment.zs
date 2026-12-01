class AtelierEquip : EventHandler
{
    CA259Session gear;
    int kind,tier;
    void Fit(CaelumPlayer user)
    {
        if(!gear)gear=new("CA259Session");
        gear.Choice=kind;gear.Tier=tier;gear.Equip(user);
        user.CurrentAir=100000;user.CurrentAnima=100000;
        user.SetRangedMagazineCount(kind,user.GetRangedMagazineCapacity(kind));
        int ammoType=CaelumRangedRules.AmmoType(kind);
        if(ammoType>=0)
        {
            let rounds=user.FindNativeAmmunition(ammoType);
            if(!rounds)rounds=Inventory(user.GiveInventoryType(CaelumInventoryService.GetAmmunitionClassName(user,ammoType)));
            if(rounds)rounds.Amount=Min(rounds.MaxAmount,32);
        }
        Console.Printf("ATELIER equipo %d T%d",kind,tier);
    }
    override void WorldTick()
    {
        let user=CaelumPlayer(players[0].mo);
        if(level.MapName!="ATELIER" || !user || level.time<12 || !user.CharacterProfile || gear)return;
        user.InitializeDirectMapCharacter();user.CharacterCreationComplete=true;user.CreationWizardOpen=false;
        user.bNOTARGET=true;user.bINVULNERABLE=true;tier=1;Fit(user);
    }
    override void NetworkProcess(ConsoleEvent e)
    {
        let user=CaelumPlayer(players[e.Player].mo);
        if(!gear || !user)return;
        if(e.Name=='atelier_weapon')kind=(kind+e.Args[0]+CaelumConstants.WEAPON_TYPE_COUNT)%CaelumConstants.WEAPON_TYPE_COUNT;
        else if(e.Name=='atelier_tier')tier=tier%3+1;
        else return;
        Fit(user);
    }
}
