version "4.14.2"
class FittingControlsObserver : StaticEventHandler
{
    override void NetworkProcess(ConsoleEvent event)
    {
        if(event.Name!="fit_observe")return;
        let user=CaelumPlayer(players[event.Player].mo);
        let room=FittingRoom(StaticEventHandler.Find('FittingRoom'));
        if(!room || !user || !user.WeaponModel || !user.ShieldModel || !user.ArmorModel)
        { Console.Printf("FIT_CHECK_FAIL uninitialized");return; }
        let w=user.WeaponModel;let s=user.ShieldModel;let a=user.ArmorModel;
        Console.Printf("FIT_CHECK %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d",
            event.Args[0],room.form,room.item,room.combination,
            w.Equipped,w.WeaponType,w.Tier,s.Equipped,s.ShieldType,s.Tier,
            a.ArmorType[0],a.ArmorType[1],a.ArmorType[2],a.ArmorType[3],
            a.Tier[0],a.Tier[1],a.Tier[2],a.Tier[3],
            user.WornVisualKeys[0],user.WornVisualKeys[1],user.WornVisualKeys[2],user.WornVisualKeys[3],
            user.WornVisualKeys[4],user.WornVisualKeys[5],user.CanUseShieldWithEquippedWeapon(),room.onFloor);
    }
}
