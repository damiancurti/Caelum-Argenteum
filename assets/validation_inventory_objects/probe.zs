class Inventory1013 : EventHandler
{
    Inventory item;
    Actor subject;
    int calibration, sequence, selectedCase;
    ui int lastObserved;
    bool keep;
    static clearscope String Expected(int i)
    {
        static const String expected[]={/*EXPECTED*/};
        return expected[i];
    }
    override void RenderOverlay(RenderEvent e)
    {
        if(calibration>0)
        {
            Screen.Dim(0x070D15,1,0,0,Screen.GetWidth(),Screen.GetHeight());
            let journal=CaelumJournalOverlay(EventHandler.Find('CaelumJournalOverlay'));
            CaelumPresentation.BeginMenu();
            for(int i=0;i<48;i++)
            {
                int index=(calibration-2)*48+i;
                if(calibration!=1 && index>=/*COUNT*/)continue;
                String path=calibration==1?"graphics/art1013mark.png":Expected(index);
                journal.DrawTexture(path,30+(i%8)*75,165+(i/8)*21,20,20);
            }
            CaelumPresentation.End();
        }
        if(sequence>0 && lastObserved!=sequence)
        {
            lastObserved=sequence;
            let panel=CaelumDebugOverlay(EventHandler.Find('CaelumDebugOverlay'));
            String path=panel.GetEquipmentSelectionIcon(CaelumPlayer(players[consoleplayer].mo));
            Console.Printf("ART1013 DETAIL %s i=%d",path==Expected(selectedCase)?"PASS":"FAIL",selectedCase);
        }
    }
    override void UiTick()
    {
        if(Menu.GetCurrentMenu()!=null && !(Menu.GetCurrentMenu() is 'CaelumLiveMenu'))Menu.GetCurrentMenu().Close();
    }
    override void WorldTick()
    {
        let u=CaelumPlayer(players[0].mo);
        if(u!=null && level.time==1){u.InitializeDirectMapCharacter();u.CharacterCreationComplete=true;u.CreationWizardOpen=false;u.bINVULNERABLE=true;u.bNOTARGET=true;}
    }
    /*RELATED_VIEWS*/
    override void NetworkProcess(ConsoleEvent e)
    {
        let u=CaelumPlayer(players[e.Player].mo);
        if(e.Name=='art1013_ready'){Console.Printf("ART1013 READY");return;}
        if(e.Name=='art1013_cal'){calibration=e.Args[0];return;}
        if(e.Name=='art1013_keep'){keep=true;return;}
        if(e.Name=='art1013_finish' && u!=null)
        {
            u.FormalInventoryFilter=0;u.FormalInventorySelectionIndex=0;
            u.RefreshFormalInventorySnapshot();
            return;
        }
        /*RELATED_MENU*/
        if(e.Name!='art1013_item' || u==null)return;
        static const String classes[]={/*CLASSES*/};
        int i=e.Args[0],mode=e.Args[1],typ=e.Args[2],tier=1;
        if(keep){item=null;subject=null;}
        if(item!=null){u.RemoveInventory(item);item.Destroy();item=null;}
        if(subject!=null){subject.Destroy();subject=null;}
        if(mode==3 || mode==4)
        {
            subject=Actor.Spawn(Name(classes[i]),u.Pos+(160,0,0),NO_REPLACE);
            if(mode==3){item=Inventory(Actor.Spawn('CaelumChestCargo',u.Pos,NO_REPLACE));CaelumChestCargo(item).Chest=CaelumStashChest(subject);if(typ==5)CaelumStashChest(subject).ChestOpen=true;}
            else {item=Inventory(Actor.Spawn('CaelumSunCargo',u.Pos,NO_REPLACE));CaelumSunCargo(item).Body=CaelumTarotRock(subject);}
        }
        else item=Inventory(Actor.Spawn(Name(classes[i]),u.Pos,NO_REPLACE));
        if(item==null){Console.Printf("ART1013 FAIL i=%d spawn=%s",i,classes[i]);return;}
        if(mode==5)
        {
            let gear=CaelumEquipmentItem(item);
            gear.EquipmentKind=typ/1024;gear.ArmorSlot=(typ%1024)/128;
            gear.Tier=(typ%128)/32;gear.ItemType=typ%32;
            gear.EquipmentSize=CaelumConstants.EQUIPMENT_SIZE_M;
            gear.PickupDataInitialized=true;gear.AcquisitionResolved=true;
        }
        if(mode==1){item.args[0]=typ;item.args[1]=tier;}
        if(mode==2)CaelumLockItem(item).LockItemType=typ;
        item.Amount=Max(item.Amount,1);item.AttachToOwner(u);
        int kind=u.GetFormalInventoryEntryKind(item);
        u.FormalInventoryFilter=Max(0,u.GetFormalInventoryFilterCategory(kind));u.RefreshFormalInventorySnapshot();
        int selected=-1;
        for(int j=0;j<u.FormalInventoryEntryCount;j++)if(u.GetFormalInventoryEntryAt(j)==item){selected=j;break;}
        if(selected>=0)u.FormalInventorySelectionIndex=selected;
        u.RefreshFormalInventorySnapshot();
        int row=selected-u.FormalInventoryVisibleStart;
        if(row<0 || row>=CaelumPlayer.FORMAL_INVENTORY_VISIBLE_ROWS){Console.Printf("ART1013 FAIL i=%d missing row %s",i,classes[i]);return;}
        String path=CaelumIconResolver.InventoryPath(kind,u.FormalInventoryRowType[row],u.FormalInventoryRowArmorSlot[row],u.FormalInventoryRowTier[row],u.FormalInventoryRowArtClass[row]);
        bool ok=path==Expected(i) && TexMan.CheckForTexture(path,TexMan.Type_MiscPatch).IsValid();
        u.ApplyFormalInventorySelection(item);selectedCase=i;sequence++;
        /*RELATED_ASSERT*/
        Console.Printf("ART1013 %s i=%d cls=%s kind=%d type=%d tier=%d slot=%d row=%d path=%s expected=%s",ok?"PASS":"FAIL",i,classes[i],kind,u.FormalInventoryRowType[row],u.FormalInventoryRowTier[row],u.FormalInventoryRowArmorSlot[row],row,path,Expected(i));
    }
}
