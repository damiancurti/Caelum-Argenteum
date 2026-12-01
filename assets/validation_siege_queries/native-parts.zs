class Query1010CarrierSubclass : CaelumContaminationCarrier {}
class Query1010InventoryMarker : Inventory {}
class Query1010PartChecks : EventHandler
{
    int Passed,Failed;

    void Check(bool okay,String label)
    {
        if(okay)Passed++;else Failed++;
        Console.Printf("PART1010 %s %s",okay ? "PASS" : "FAIL",label);
    }

    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name!="ca1010_parts")return;
        let a=Actor.Spawn("CaelumGateBlocker",(148,148,0),NO_REPLACE);
        let b=Actor.Spawn("CaelumVehiclePart",(175,148,0),NO_REPLACE);
        if(a==null || b==null){Check(false,"fixture pieces spawned");return;}
        // The same calls work with an empty, single-item or mixed inventory.
        let store=CaelumContaminationStorage.GetCarrier(a,true,null);
        Check(store!=null && CaelumContaminationStorage.Get(a)==store,"native carrier at inventory head");
        let alias=Inventory(Actor.Spawn("Query1010CarrierSubclass",a.Pos,NO_REPLACE));
        alias.AttachToOwner(a);
        Check(a.Inv==alias && CaelumContaminationStorage.GetCarrier(a,false,null)==store,
            "subclass at the head preserves exact-type fallback");
        let marker=Inventory(Actor.Spawn("Query1010InventoryMarker",a.Pos,NO_REPLACE));
        marker.AttachToOwner(a);
        Check(a.Inv==marker && CaelumContaminationStorage.GetCarrier(a,false,null)==store,
            "unrelated first item preserves the existing record");
        let pair=new("CaelumContaminationContact");pair.First=a;pair.Second=b;
        CaelumContaminationStorage.Set(a,80);CaelumContaminationStorage.Set(b,20);
        double area=CaelumContaminationData.BODY_CONTACT_M2;
        double expected=CaelumContaminationRules.AfterContact(20,80,area,3,1);
        pair.Exchange(3);
        Check(Abs(CaelumContaminationStorage.Value(b)-expected)<0.0000001
            && CaelumContaminationStorage.Value(a)==80,"body contact preserves donor and receiver dose");
        a.SetOrigin((a.Pos.X,a.Pos.Y,b.Pos.Z+b.Height),false);
        CaelumContaminationStorage.Set(a,12);CaelumContaminationStorage.Set(b,63);
        expected=CaelumContaminationRules.AfterContact(12,63,CaelumContaminationData.FOOT_CONTACT_M2,3,1);
        pair.Exchange(3);
        Check(Abs(CaelumContaminationStorage.Value(a)-expected)<0.0000001
            && CaelumContaminationStorage.Value(b)==63,"stacked pieces reverse donor using foot contact area");
        CaelumContaminationStorage.Set(a,25);CaelumContaminationStorage.Set(b,25);pair.Exchange(3);
        Check(CaelumContaminationStorage.Value(a)==25 && CaelumContaminationStorage.Value(b)==25,
            "equal concentrations produce no transfer");
        pair.Destroy();
        Console.Printf("PART1010 RESULT passes=%d failures=%d",Passed,Failed);
    }
}
