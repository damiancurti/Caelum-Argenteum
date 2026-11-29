// Diagnóstico de puertas urbanas. El uso, la colisión y el viaje pertenecen al juego.
class UrbanHouseReviewMarker : Actor
{
    Default { +NOINTERACTION +NOGRAVITY }
    States { Spawn: TNT1 A -1; Stop; }
}

class UrbanHouseReview : EventHandler
{
    static String Street(int sheet)
    {
        if (sheet == 3) return "CABARRAS";
        if (sheet == 4) return "CABAPLAN";
        if (sheet == 84) return "CABAIRES";
        return String.Format("CAAT%02d", sheet);
    }

    static CaelumUrbanHousePortal FindDoor(int sheet, int unit, int inside)
    {
        let it = ThinkerIterator.Create("CaelumUrbanHousePortal");
        CaelumUrbanHousePortal door;
        while ((door = CaelumUrbanHousePortal(it.Next())) != null)
        {
            if (door.args[0] == unit && door.args[1] == inside && door.args[2] == sheet)
                return door;
        }
        return null;
    }

    static void Check(bool ok, String label)
    {
        Console.Printf("URBAN952 %s %s map=%s", ok ? "PASS" : "FAIL", label, level.MapName);
    }

    static void CheckCoreServices(int unit, bool inside)
    {
        let content = CaelumBuenosAiresContent.Find();
        if (content == null) { Check(false,"capital services"); return; }
        int live=0, beds=0, chairs=0, fixtures=0, fountains=0;
        bool identifiers=true;
        for (uint i=0; i<content.Services.Size(); i++)
        {
            let obj=content.Services[i];
            if(obj==null)continue;
            live++;
            if(obj is 'CaelumRestBed') beds++;
            if(obj is 'CaelumRestChair') chairs++;
            if(obj is 'CaelumFountain') fountains++;
            let tap=CaelumDomesticFixture(obj);
            if(tap!=null) { fixtures++; if(!tap.Installed || tap.House!=160+unit) identifiers=false; }
        }
        if(inside) Check(live==5 && beds==1 && chairs==1 && fixtures==3 && identifiers,"capital services");
        else Check(live==43 && fixtures==1 && fountains==1,"capital services");
    }

    override void NetworkProcess(ConsoleEvent e)
    {
        if (e.Name != "urban952_seed" && e.Name != "urban952_aim" && e.Name != "urban952_arrival"
            && e.Name != "urban952_mark" && e.Name != "urban952_count" && e.Name != "urban952_vote"
            && e.Name != "urban952_cancelled") return;
        let user = CaelumPlayer(players[e.Player].mo);
        if (user == null) { Check(false, "missing player"); return; }
        if (e.Name == "urban952_seed")
        {
            for (int i=0; i<MAXPLAYERS; i++)
            {
                if (!playeringame[i]) continue;
                let member = CaelumPlayer(players[i].mo);
                if (member == null) continue;
                member.SessionIdentityPending=false; member.ProfileDeparted=false;
                member.CharacterCreationComplete=true; member.CreationWizardOpen=false;
                let record=member.GetPersistentCharacterState(true); record.ProfileCommitted=true;
                member.bInvulnerable=true;
            }
            return;
        }
        if (e.Name == "urban952_vote")
        {
            let vote = CaelumCooperativeTravel.View(user);
            bool offered = vote != null && vote.Opened && vote.Kind == CaelumCooperativeTravel.HOUSE;
            Check(offered && vote.Request(user, e.Args[0], vote.Serial), "cooperative response");
            return;
        }
        int sheet = e.Args[0], unit = e.Args[1], inside = e.Args[2];
        String expected = inside != 0 ? String.Format("UH%02d%03d", sheet, unit) : Street(sheet);
        bool right = level.MapName == expected;
        if (e.Name == "urban952_cancelled")
        {
            Check(right && CaelumCooperativeTravel.View(user) == null, "declined at origin");
            return;
        }
        if (e.Name == "urban952_arrival")
        {
            Check(right, "arrival");
            if (right && sheet==84) CheckCoreServices(unit,inside!=0);
            if (right && sheet==70 && inside!=0) Check(user.waterlevel==0,"dry submerged-city dwelling");
            for (int i=0; i<MAXPLAYERS; i++)
            {
                if (!playeringame[i] || players[i].mo == null) continue;
                let member = players[i].mo;
                Console.Printf("URBAN952 POS %s %d %d %d %d %.3f %.3f", level.MapName, sheet, unit,
                    inside, i, member.Pos.X, member.Pos.Y);
            }
            return;
        }
        if (e.Name == "urban952_mark")
        {
            Check(Actor.Spawn("UrbanHouseReviewMarker", user.Pos, NO_REPLACE) != null, "mark independent state");
            return;
        }
        if (e.Name == "urban952_count")
        {
            let it = ThinkerIterator.Create("UrbanHouseReviewMarker");
            int count=0; while (it.Next() != null) count++;
            Check(count == e.Args[0], "independent state");
            return;
        }
        let door = FindDoor(sheet, unit, inside);
        if (!right || door == null) { Check(false, "aim missing door"); return; }
        vector2 normal = (Cos(door.Angle), Sin(door.Angle));
        static const int distances[] = { 48, 34, 28, 40, 54 };
        user.Angle=door.Angle+180; user.Pitch=0; user.Vel=(0,0,0);
        bool fits = false;
        for (int j=0; j<distances.Size(); j++)
        {
            user.SetOrigin(door.Pos + (normal.X*distances[j], normal.Y*distances[j], 0), false);
            user.FindFloorCeiling();
            if (user.TestMobjLocation() && CaelumUseGeometry.AimedAt(user,door)) { fits=true; break; }
        }
        user.ClearInterpolation(); Check(fits,"aim");
        if (!inside)
        {
            vector2 behind = door.Pos.XY - normal * 48;
            let sector = level.PointInSector(behind);
            double roof = sector.floorplane.ZatPoint(behind);
            // Una masa exterior cierra el paso a cota de peatón y termina antes del cielo.
            Check(roof > user.Pos.Z + user.Height && roof < sector.ceilingplane.ZatPoint(behind),
                "filled footprint and finite roof");
        }
    }
}
