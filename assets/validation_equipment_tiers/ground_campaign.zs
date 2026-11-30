version "4.14.2"
class GroundFinishCampaignCheck : StaticEventHandler
{
    override void NetworkProcess(ConsoleEvent event)
    {
        if(event.Name!="ground_campaign")return;
        int checked=0;
        for(int slot=0;slot<6;slot++)
        {
            int count=slot==0?CaelumConstants.WEAPON_TYPE_COUNT
                :slot==1?CaelumConstants.SHIELD_TYPE_COUNT:CaelumConstants.ARMOR_EQUIPPABLE_TYPE_COUNT;
            for(int kind=0;kind<count;kind++) for(int tier=1;tier<=3;tier++)
            {
                Class<CaelumEquipmentItem> pickup=slot==0?'CaelumWeaponPickup':slot==1?'CaelumShieldPickup':'CaelumArmorPickup';
                let item=CaelumEquipmentItem(Actor.Spawn(pickup,players[0].mo.Pos+(100,0,0),NO_REPLACE));
                item.args[0]=slot<2?kind:slot-2;
                item.args[1]=slot<2?tier:kind;
                item.args[2]=slot<2?0:tier;
                if(slot==0 && CaelumSupportImplementData.IsSupport(kind))
                    item.args[4]=CaelumConstants.ESSENCE_QUINTESSENCE+1;
                item.bSpecial=false;
                item.UpdateWorldSprite();
                int actual=level.MapName=="MAP02" || (slot==0 && kind>=20 && kind<=22)?1:tier;
                int bank=slot==0 && CaelumSupportArt.Legacy(kind)<0?CaelumSupportArt.Index(kind):-1;
                int original=item.Frame;
                int expected=FrameFor(slot,actual,bank);
                item.SetGroundDisplayTier(tier);
                int displayed=item.Frame;
                item.SetGroundDisplayTier(0);
                if(item.PreviewItemType()!=kind || item.PreviewTier()!=actual || original!=expected
                    || displayed!=FrameFor(slot,tier,bank) || item.Frame!=original)
                    Console.Printf("FLOOR994_FAIL %s slot=%d kind=%d tier=%d",level.MapName,slot,kind,tier);
                item.Destroy();
                checked++;
            }
        }
        Console.Printf("FLOOR994_COMPLETE %s %d",level.MapName,checked);
    }
    static int FrameFor(int slot,int tier,int bank)
    {
        if(slot==2)return tier;                        // B/C/D para los cascos de #933.
        if(bank>=0)return bank*3+tier-1;              // S479 conserva el modelo por implemento.
        return tier==1?0:tier+22;                      // A/Y/Z para equipos de suelo.
    }
}
