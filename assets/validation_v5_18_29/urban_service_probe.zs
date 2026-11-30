// Sólo para el escenario de prueba. La carga, el agua y el duelo usan los servicios del juego.
class UrbanWaterReceipt : Inventory
{
    int House;
    double Liters, Stamp;
    Default { Inventory.MaxAmount 1; Inventory.InterHubAmount 1; +INVENTORY.UNDROPPABLE }
    States { Spawn: TNT1 A -1; Stop; }
}

class UrbanServiceReview : StaticEventHandler
{
    Actor caster,opponent;
    vector3 casterOrigin,opponentOrigin;
    int returnDeadline;
    static void Check(bool ok, String label)
    { Console.Printf("SERVICE952 %s %s map=%s",ok?"PASS":"FAIL",label,level.MapName); }

    static bool Approach(CaelumPlayer user, CaelumDomesticFixture tap)
    {
        for(int i=0;i<8;i++)
        {
            double angle=tap.Angle+i*45;
            double gap=user.Radius+tap.Radius+6;
            user.SetOrigin(tap.Pos+(Cos(angle)*gap,Sin(angle)*gap,0),false);
            user.FindFloorCeiling();user.Angle=angle+180;user.Pitch=0;user.Vel=(0,0,0);
            if(user.TestMobjLocation() && tap.CanReach(user))return true;
        }
        return false;
    }

    static void Water(CaelumPlayer user, int house, bool fill)
    {
        let manager=CaelumBuenosAiresContent.Find();
        CaelumDomesticFixture sink,bath;
        if(manager!=null)for(uint i=0;i<manager.Services.Size();i++)
        {
            let tap=CaelumDomesticFixture(manager.Services[i]);
            if(tap==null || !tap.Installed || tap.House!=house)continue;
            if(tap is 'CaelumDomesticSink')sink=tap;
            if(tap is 'CaelumDomesticBathtub')bath=tap;
        }
        if(sink==null || bath==null || !Approach(user,sink)){Check(false,"reachable sink");return;}
        Check(true,"reachable sink");
        let receipt=UrbanWaterReceipt(user.FindInventory("UrbanWaterReceipt"));
        let reserve=CaelumDomesticWater.Get(house);
        if(reserve==null){Check(false,"water reserve");return;}
        if(fill)
        {
            let bottle=CaelumWaterContainer(user.GiveInventoryType("CaelumBottleSmall"));
            if(bottle==null){Check(false,"empty bottle");return;}
            bottle.WaterLiters=0;
            double before=sink.AvailableWater(user);
            bool filled=sink.Fill(user,bottle);
            Check(filled && bottle.IsPotable() && bottle.WaterLiters>0
                && Abs(before-reserve.Liters-bottle.WaterLiters)<0.001,"filled from sink");
            if(receipt==null)receipt=UrbanWaterReceipt(user.GiveInventoryType("UrbanWaterReceipt"));
            if(receipt==null){Check(false,"water receipt");return;}
            receipt.House=house;receipt.Liters=reserve.Liters;receipt.Stamp=reserve.Stamp;
        }
        if(receipt==null){Check(false,"saved water receipt");return;}
        if(!Approach(user,bath)){Check(false,"reachable bathtub");return;}
        double bathtub=bath.AvailableWater(user);
        double expected=Min(CaelumDomesticWaterData.CAPACITY_LITERS,receipt.Liters
            +Max(0.0,reserve.Stamp-receipt.Stamp)*CaelumDomesticWaterData.REFILL_LITERS_PER_WORLD_MINUTE/60.0);
        if(receipt.House==house)
            Check(Abs(bathtub-expected)<0.001,"shared saved reserve");
        else
            Check(CaelumDomesticWater.Raw(receipt.House)!=null && reserve!=CaelumDomesticWater.Raw(receipt.House)
                && Abs(bathtub-CaelumDomesticWaterData.CAPACITY_LITERS)<0.001,"separate reserve");
    }

    void Justice(CaelumPlayer user)
    {
        let arena=CaelumJusticeGeometry.Get();
        if(arena==null){Check(false,"justice arena");return;}
        Actor other;
        for(int i=0;i<8;i++)
        {
            double angle=user.Angle+i*45;
            other=Actor.Spawn("CaelumPassiveGiantRat",user.Pos+(Cos(angle)*64,Sin(angle)*64,0),NO_REPLACE);
            if(other!=null && other.TestMobjLocation() && CaelumMajorTargets.Visible(user,other))break;
            if(other!=null)other.Destroy();
            other=null;
        }
        if(other==null){Check(false,"visible justice target");return;}
        vector3 first=user.Pos,second=other.Pos;
        bool started=CaelumTarotJustice.Start(user,other,TICRATE*10);
        let link=CaelumJusticeLink.View(user);
        bool paired=started && link!=null && link.Duel!=null && CaelumJusticeLink.Bound(other)
            && user.CurSector==arena && other.CurSector==arena;
        Check(paired,"justice paired");
        if(!paired){other.Destroy();return;}
        caster=user;opponent=other;casterOrigin=first;opponentOrigin=second;
        returnDeadline=level.time+3*TICRATE;
        link.Duel.ReturnNow();
    }

    override void WorldTick()
    {
        if(caster==null || opponent==null)return;
        let arena=CaelumJusticeGeometry.Get();
        bool back=!CaelumJusticeLink.Bound(caster) && !CaelumJusticeLink.Bound(opponent);
        if(!back && level.time<returnDeadline)return;
        Check(back && caster.CurSector!=arena && opponent.CurSector!=arena
            && (caster.Pos-casterOrigin).Length()<=CaelumMajorArcanaData.JUSTICE_RETURN_MU
            && (opponent.Pos-opponentOrigin).Length()<=CaelumMajorArcanaData.JUSTICE_RETURN_MU,"justice returned");
        Console.Printf("SERVICE952 RETURN complete=%d walked=%.2f,%.2f map=%s",back,
            (caster.Pos-casterOrigin).Length(),(opponent.Pos-opponentOrigin).Length(),level.MapName);
        opponent.Destroy();caster=null;opponent=null;
    }

    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name!="urban952_water" && e.Name!="urban952_justice")return;
        let user=CaelumPlayer(players[e.Player].mo);
        if(user==null){Check(false,"player");return;}
        if(e.Name=="urban952_water")
        {
            vector3 entry=user.Pos;double facing=user.Angle;
            Water(user,e.Args[0],e.Args[1]!=0);
            user.SetOrigin(entry,false);user.Angle=facing;user.FindFloorCeiling();user.ClearInterpolation();
        }
        else Justice(user);
    }
}
