// La inspección toma una instantánea local y nunca equipa, repara ni gasta munición.
class CaelumInspectMenu : CaelumFolio
{
    static String L(String key){return StringTable.Localize("CA_INSPECT_"..key,false);}
    void Detail(int row,String key,String value)
    {
        Ink(610,181+row*54,322,L(key),Font.CR_TAN);
        Ink(949,181+row*54,232,value,Font.CR_WHITE);
    }
    override void Drawer()
    {
        if(Reader==null)return;
        let gear=Reader.WeaponModel;
        bool armed=gear!=null && gear.Equipped;
        Paper(L("TITLE"),armed?CaelumDisplayNames.FormatWeaponName(gear.WeaponType,gear.Tier):L("NOTE"));
        Box(80,155,485,392,0x332619);
        if(armed)
        {
            String path=CaelumIconResolver.InventoryPath(CaelumConstants.EQUIPMENT_KIND_WEAPON,gear.WeaponType,0,gear.Tier);
            if(path!="")Art(135,161,378,378,path);
            Detail(0,"DAMAGE",String.Format("%.1f",gear.GetDamage()));
            Detail(1,"LOAD",String.Format("%.2f kg",gear.GetWeight()));
            int maximum=gear.GetMaximumDurability();
            Detail(2,"STATE",String.Format("%d / %d",gear.Durability,maximum));
            let dirt=gear.ContaminationState;
            if(dirt!=null)Detail(3,"DIRT",String.Format("%.2f",dirt.Concentration));
            Detail(4,"RATE",String.Format("%.2f s",double(gear.GetAttackTics())/TICRATE));
            if(maximum>0)
            {
                Box(610,487,553,13,0x463724);
                double fraction=Clamp(double(gear.Durability)/maximum,0.,1.);
                if(fraction>0)Box(610,487,553*fraction,13,0xb69646);
            }
        }
        else
        {
            let journal=CaelumLiveMenu.Journal();
            String gloves="";
            for(int i=0;i<Reader.LedgerRows.Size();i++)
            {
                let row=Reader.LedgerRows[i];
                if(!row.Equipped || row.Slot!=CaelumConstants.ARMOR_SLOT_HANDS)continue;
                gloves=CaelumIconResolver.InventoryPath(row.Kind,row.SubType,row.Slot,row.Tier,row.ArtClass);
                Detail(0,"HAND",journal.FormatInventoryEntryName(row.Kind,row.SubType,row.Slot,row.Tier,row.SizeCode,row.Essence));
                Detail(1,"LOAD",String.Format("%.2f kg",row.Weight));
                if(row.Maximum>0)Detail(2,"STATE",String.Format("%.0f / %.0f",row.Current,row.Maximum));
                break;
            }
            if(gloves!="")Art(135,161,378,378,gloves);
            else Ink(143,322,344,StringTable.Localize("CA_UNARMED_NAME",false),Font.CR_GOLD,3);
            Detail(4,"HAND",L(Reader.AppearanceHasGloves?"GRIP":"BARE"));
        }
        Ink(85,610,770,L("HELP"),Font.CR_TAN);
    }
    override void Init(Menu parent,ListMenuDescriptor desc)
    {
        Super.Init(parent,desc);
        if(Reader!=null && (Reader.WeaponModel==null || !Reader.WeaponModel.Equipped))
        {menuactive=Menu.OnNoPause;EventHandler.SendNetworkEvent("ca_ledger_read");}
    }
    override bool MenuEvent(int key,bool controller)
    {
        if(key==MKEY_Back || key==MKEY_Enter)Close();
        return true;
    }
}