version "4.10"
class WorldArtVisit : StaticEventHandler
{
    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name=='worldforms_ore'){TestMinerals();return;}
        if(e.Name!='worldforms_check')return;
        let it=ThinkerIterator.Create("Actor");
        Actor item;int counts[3];int total=0;
        while((item=Actor(it.Next()))!=null)
        {
            String key=CaelumWorldPropForms.ModelKey(item.GetClassName());
            if(key.Length()==0)continue;
            counts[CaelumWorldPropAppearance.SiteForm(item.Pos)]++;total++;
        }
        Console.Printf("PROPS1014 %s total=%d forms=%d,%d,%d",level.MapName,total,counts[0],counts[1],counts[2]);
        let wardrobe=CaelumWardrobe(ThinkerIterator.Create("CaelumWardrobe").Next());
        if(!wardrobe)return;
        if(e.Args[0]!=0)
        {
            wardrobe.ChestOpen=e.Args[0]==1;
            wardrobe.RefreshChestVisual();
        }
        if(wardrobe.ChestVisual==null){Console.Printf("PROPS1014 MISSING wardrobe");return;}
        Console.Printf("CABINET1014 %s %s form=%d radius=%.3f height=%.3f x=%.2f y=%.2f z=%.2f",
            level.MapName,wardrobe.ChestVisual.GetClassName(),wardrobe.WorldPropFormStamp,
            wardrobe.Radius,wardrobe.Height,wardrobe.Pos.X,wardrobe.Pos.Y,wardrobe.Pos.Z);
    }

    static void TestMinerals()
    {
        let who=CaelumPlayer(players[0].mo);
        if(!who || level.MapName!="CAAT05")return;
        static const int ids[]={49,50,51,52,54,55,56,57,58,61,62,63,64,65,66,92,93};
        Actor toucher=who;
        for(int i=0;i<17;i++)
        {
            let ore=CaelumMaterialPickup(Actor.Spawn("CaelumMaterialPickup",who.Pos+(80+i*8,20,8),NO_REPLACE));
            ore.args[0]=ids[i];ore.args[1]=1;ore.Amount=3;ore.UpdateMaterialVisuals();
            int stamp=ore.MineralFormStamp;
            bool picked=ore.CallTryPickup(toucher);
            CaelumMaterialPickup held=null;
            for(Inventory inv=who.Inv;inv!=null;inv=inv.Inv)
            {
                let possible=CaelumMaterialPickup(inv);
                if(possible && possible.GetSpecialType()==ids[i] && possible.GetSpecialTier()==1){held=possible;break;}
            }
            if(!picked || !held){Console.Printf("ORE1014 FAIL pickup %d",ids[i]);if(!ore.bDestroyed)ore.Destroy();continue;}
            int before=held.Amount;
            let dropped=CaelumMaterialPickup(held.CreateTossable(1));
            if(!dropped){Console.Printf("ORE1014 FAIL drop %d",ids[i]);continue;}
            dropped.UpdateMaterialVisuals();
            bool pass=held.Amount==before-1 && dropped.Amount==1 && dropped.GetSpecialType()==ids[i] &&
                      dropped.Icon==held.Icon && dropped.MineralFormStamp==stamp && dropped.frame==stamp-1;
            Console.Printf("ORE1014 %d %d %d %d %d %d",ids[i],pass,stamp-1,held.Amount,dropped.Amount,before);
        }
        let vein=CaelumMineralVeinEnvironmentProp(Actor.Spawn("CaelumVeinCopper",who.Pos+(120,25,0),NO_REPLACE));
        bool emitted=vein!=null && vein.SpawnExtractedMaterial(who,7);
        Console.Printf("EXTRACT1014 %d",emitted);
    }
}
