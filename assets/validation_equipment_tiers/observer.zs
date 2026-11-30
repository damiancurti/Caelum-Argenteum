version "4.14.2"
class EquipmentTierObserver : StaticEventHandler
{
    int subject,signature;
    bool logged;
    override void NetworkProcess(ConsoleEvent event)
    {
        if(event.Name=="tier_photo"){subject=event.Args[0];signature=0;logged=false;return;}
        if(event.Name=="tier_campaign" && level.MapName=="MAP03")
        {
            for(int k=20;k<=22;k++)
            {
                for(int t=1;t<=3;t++)
                {
                    let item=CaelumWeaponPickup(Actor.Spawn('CaelumWeaponPickup',(160,32,0),NO_REPLACE));
                    if(!item)return;
                    item.args[0]=k;item.args[1]=t;item.UpdateWorldSprite();
                    Console.Printf("SINGLE_CAMPAIGN %d %d %d %d",k,t,item.PreviewTier(),CaelumWeaponModel.ResolveTierFor(k,t));
                    item.Destroy();
                }
            }
        }
    }
    override void WorldTick()
    {
        if(!subject || level.MapName!="VESTIDOR")return;
        let room=FittingRoom(StaticEventHandler.Find('FittingRoom'));
        let p=CaelumPlayer(players[0].mo);
        int index=subject-1, floor=index%2;
        int tier=1+(index/2)%3, item=(index/6)%60, form=(index/6)/60;
        if(!room || !p || !p.WeaponModel || !p.ShieldModel || !p.ArmorModel ||
           !room.hideHUD || room.item!=item || room.form!=form || room.combination || int(room.onFloor)!=floor){signature=0;return;}
        static const int slots[]={SLOTS};
        static const int kinds[]={KINDS};
        int slot=slots[item],kind=kinds[item], actualKind, actualTier;
        if(slot==0){actualKind=p.WeaponModel.WeaponType;actualTier=p.WeaponModel.Tier;}
        else if(slot==1){actualKind=p.ShieldModel.ShieldType;actualTier=p.ShieldModel.Tier;}
        else {actualKind=p.ArmorModel.ArmorType[slot-2];actualTier=p.ArmorModel.Tier[slot-2];}
        if(actualKind!=kind || p.WornVisualKeys[slot]<1){signature=0;return;}
        for(int i=0;i<6;i++)if(i!=slot && p.WornVisualKeys[i]>0){signature=0;return;}
        CHECK_TIER
        int spr=-1,frame=-1,pickupTier=-1;
        if(floor)
        {
            let ground=GROUND;
            if(!ground || ground.bInvisible || ground.PreviewItemType()!=kind){signature=0;return;}
            spr=ground.sprite;frame=ground.frame;pickupTier=ground.PreviewTier();
        }
        signature=subject;
        if(!logged)
        {
            Console.Printf("TIER_RENDER %d %d %d %d %d %d %d %d %d %d %d %d",subject,form,item,slot,kind,tier,floor,actualTier,p.WornVisualKeys[slot],spr,frame,pickupTier);
            logged=true;
        }
    }
    override void RenderOverlay(RenderEvent event)
    {
        if(!signature)return;
        Screen.Dim(0xFF00FF,1,0,0,8,12);
        for(int bit=0;bit<15;bit++)Screen.Dim((signature & (1<<bit))?0xFFFFFF:0,1,8+bit*8,0,8,12);
    }
}
