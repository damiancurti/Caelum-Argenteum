version "4.14.2"
class EquipmentFinishSaveCheck : StaticEventHandler
{
    void Acquire(CaelumPlayer p, Class<CaelumEquipmentItem> cls, int slot, int kind, int tier)
    {
        let item=CaelumEquipmentItem(Actor.Spawn(cls,p.Pos+(48,0,0),NO_REPLACE));
        if(!item)return;
        item.args[0]=slot<0?kind:slot;
        item.args[1]=slot<0?tier:kind;
        item.args[2]=slot<0?0:tier;
        int category=item.PreviewEquipmentKind(),size=item.PreviewEquipmentSize(p);
        Actor toucher=p;
        if(!item.CallTryPickup(toucher)){Console.Printf("FINISH_FAIL pickup %d",category);return;}
        item=p.FindNativeEquipmentItem(category,kind,slot,tier,size);
        if(!item){Console.Printf("FINISH_FAIL identity %d",category);return;}
        p.EquipmentSelectionKind=category;
        p.EquipmentSelectionItemId=item.ItemId;
        p.EquipmentSelectionWeaponType=kind;
        p.EquipmentSelectionShieldType=kind;
        p.EquipmentSelectionArmorType=kind;
        p.EquipmentSelectionSlot=Max(0,slot);
        p.EquipmentSelectionTier=tier;p.EquipmentSelectionSize=size;
        p.RefreshEquipmentSelectionPreview();
        p.EquipSelectedNativeEquipment();
    }
    override void NetworkProcess(ConsoleEvent e)
    {
        if(level.MapName!="MAP01")return;
        let p=CaelumPlayer(players[0].mo);
        if(!p || !p.CharacterProfile)return;
        if(e.Name=='finish994_make')
        {
            Acquire(p,'CaelumWeaponPickup',-1,CaelumConstants.WEAPON_TYPE_DAGGER,3);
            Acquire(p,'CaelumShieldPickup',-1,CaelumConstants.SHIELD_TYPE_BUCKLER,2);
            Acquire(p,'CaelumArmorPickup',CaelumConstants.ARMOR_SLOT_HANDS,CaelumConstants.ARMOR_TYPE_LIGHT,3);
        }
        if(e.Name=='finish994_read')
        {
            p.UpdateWorldCarbineVisual();
            Console.Printf("FINISH_SAVE %d %d %d %d %d %d %d %d %d",p.ActiveWeaponItemId,p.EquippedShieldItemId,
                p.EquippedArmorItemId[CaelumConstants.ARMOR_SLOT_HANDS],p.WeaponModel.Tier,p.ShieldModel.Tier,
                p.ArmorModel.Tier[CaelumConstants.ARMOR_SLOT_HANDS],p.WornVisualKeys[0],p.WornVisualKeys[1],p.WornVisualKeys[4]);
        }
    }
}
