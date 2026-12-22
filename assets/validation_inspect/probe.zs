class InspectQA : EventHandler
{
    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name!="qa_weapon")return;
        let user=CaelumPlayer(players[e.Player].mo);
        let w=user.WeaponModel;if(w==null)return;
        w.WeaponType=CaelumConstants.WEAPON_TYPE_SHOTGUN;
        w.Equipped=true;w.Tier=1;w.Durability=w.GetMaximumDurability();
        Console.Printf("ChartQA equipped=%d wear=%d",w.Equipped,w.Durability);
    }
}