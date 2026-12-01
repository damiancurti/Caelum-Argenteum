    void RelatedViews(CaelumPlayer user, Inventory entry, int i)
    {
        let material=CaelumMaterialPickup(entry);
        if(material!=null && CaelumKitchenData.Edible(material.args[0]))
            material.Amount=Max(material.Amount,CaelumKitchenData.PORTION_GRAMS);
        if (CaelumQuickUse.Eligible(user,entry))
        {
            user.InvSel=entry;
            let expectedTexture=TexMan.CheckForTexture(Expected(i),TexMan.Type_MiscPatch);
            bool correct=expectedTexture.IsValid() && CaelumIconResolver.QuickItemTexture(entry)==expectedTexture;
            Console.Printf("ART1013 QUICK %s i=%d",correct?"PASS":"FAIL",i);
        }
        let gear=CaelumEquipmentItem(entry);
        if (!CaelumCraftingBrowser.Accessible(user,gear)) return;
        let browser=CaelumCraftingBrowser.Get(user);
        for (int mode=CaelumCraftingBrowser.REPAIR;mode<=CaelumCraftingBrowser.DISMANTLE;mode++)
        {
            browser.Mode=mode;browser.SelectedWeaponId=gear.ItemId;browser.PreviewWeapon(user);
            Console.Printf("ART1013 %s %s i=%d",mode==CaelumCraftingBrowser.REPAIR?"REPAIR":"DISMANTLE",
                browser.Icon==Expected(i)?"PASS":"FAIL",i);
        }
    }
