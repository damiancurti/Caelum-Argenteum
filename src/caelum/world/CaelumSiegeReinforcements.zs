class CaelumSiegeCrewSlot : Object play
{
    Actor Machine;
    vector3 Position, Offset;
    int Lane;
}

// Una sola autoridad por puerto. Todos los campos se guardan con el mapa.
class CaelumSiegeReinforcements : Object play
{
    int Revision, Successful, Living, Remaining, Pending, GroupStart;
    int TacticsRevision,Withheld;
    int NextOpportunity, PlacementCursor, PlacementFailures, Opportunities;
    bool Enabled, Stopped, Registering;
    bool Placed[CaelumReinforcementData.GROUP_SIZE];
    Array<CaelumSiegeCrewSlot> InitialCrew;

    void Initialize(CaelumPortSiege port, bool fresh)
    {
        if(Revision>=CaelumReinforcementData.REVISION)return;
        if(Revision>0)
        {
            // Revisión idempotente: conservar identidades, tanda y plazo.
            if(Enabled)Remaining=Max(0,CaelumReinforcementData.TOTAL-Successful-Withheld);
            Revision=CaelumReinforcementData.REVISION;
            RefreshLiving(port);
            return;
        }
        Enabled=fresh && CaelumPortData.IsSouth()
            && (CaelumCityData.Enabled() || CVar.GetCVar("ca_test_siege_reinforcements").GetBool());
        if(!fresh)
            for(int i=0;i<port.Attackers.Size();i++)
                if(port.Attackers[i]!=port.Boss)Successful++;
        Remaining=Enabled ? CaelumReinforcementData.TOTAL : 0;
        NextOpportunity=level.time; // Primer grupo al desplegar; luego 350 tics.
        Revision=CaelumReinforcementData.REVISION;
        RefreshLiving(port);
    }

    void QueueCrew(Actor machine, vector3 position, vector3 offset, int lane)
    {
        let slot=new("CaelumSiegeCrewSlot");
        slot.Machine=machine;slot.Position=position;slot.Offset=offset;slot.Lane=lane;
        InitialCrew.Push(slot);
    }

    void RefreshLiving(CaelumPortSiege port)
    {
        Living=port.LivingHostilePopulation();
    }

    bool Fits(CaelumMandinga body)
    {
        if(!body.TestMobjLocation() || Abs(body.Pos.Z-body.FloorZ)>1)return false;
        // TestMobjLocation cubre sólidos/geometría. También se evitan cuerpos
        // no sólidos en el suelo sin cambiar su ciclo de vida ni eliminarlos.
        let nearby=BlockThingsIterator.Create(body,body.Radius);
        while(nearby.Next())
        {
            let other=nearby.thing;
            if(other==body || !(other is "CaelumCombatActor"))continue;
            if((other.Pos.XY-body.Pos.XY).Length()<other.Radius+body.Radius
                && other.Pos.Z<(body.Pos.Z+body.Height) && (other.Pos.Z+other.Height)>body.Pos.Z)return false;
        }
        return true;
    }

    bool Place(CaelumPortSiege port, int slot)
    {
        int ordinal=GroupStart+slot;
        CaelumSiegeCrewSlot crew=ordinal<InitialCrew.Size() ? InitialCrew[ordinal] : null;
        vector3 position=crew!=null ? crew.Position : CaelumPortData.FormationPosition(PlacementCursor);
        if(crew==null)PlacementCursor=(PlacementCursor+1)%CaelumReinforcementData.FORMATION_SLOTS;
        let body=CaelumMandinga(Actor.Spawn("CaelumMandinga",position,NO_REPLACE));
        if(body==null){PlacementFailures++;return false;}
        if(!Fits(body))
        {
            body.ClearCounters();body.Destroy();PlacementFailures++;
            // El puesto original puede estar ocupado. La misma identidad entra
            // por la formación y camina a su máquina con la IA ya existente.
            if(crew==null)return false;
            position=CaelumPortData.FormationPosition(PlacementCursor);
            PlacementCursor=(PlacementCursor+1)%CaelumReinforcementData.FORMATION_SLOTS;
            body=CaelumMandinga(Actor.Spawn("CaelumMandinga",position,NO_REPLACE));
            if(body==null)return false;
            if(!Fits(body)){body.ClearCounters();body.Destroy();PlacementFailures++;return false;}
        }
        Registering=true;
        // #415: Spawn difiere PostBeginPlay hasta volver al motor. La admision
        // resumida necesita el mismo perfil ahora; la guarda impide repetirlo.
        if(port.AbsentBattle!=null && port.AbsentBattle.Busy && !body.CombatProfileInitialized)body.PostBeginPlay();
        let entry=port.RegisterAttacker(body);
        Registering=false;
        if(entry==null){body.ClearCounters();body.Destroy();PlacementFailures++;return false;}
        entry.Lane=crew!=null ? crew.Lane : CaelumBarracasData.IsCurrent()
            ? (ordinal/CaelumReinforcementData.GROUP_SIZE)%CaelumBarracasFrontData.RAM_COUNT : port.NearestLane(position.X);
        entry.ExitNode=port.Exits[entry.Lane];
        if(crew!=null)
        {
            entry.CrewOffset=crew.Offset;
            if(crew.Machine is "CaelumBatteringRam")CaelumBatteringRam(crew.Machine).AssignCrew(entry);
            else if(crew.Machine is "CaelumCannon")CaelumCannon(crew.Machine).AssignOperator(body);
        }
        if(CaelumBarracasData.IsCurrent())CaelumBarracasMarch.Pending(entry);
        Placed[slot]=true;Successful++;Living++;Remaining--;Pending--;
        port.CommandDirty=true;
        return true;
    }

    void Tick(CaelumPortSiege port)
    {
        if(!Enabled)return;
        if(Stopped)return;
        if(port.BattleResolved()){Stopped=true;return;}
        if(Remaining==0)return;
        double now=CaelumBattleDirector.CivilNow(port);
        if(port.Director!=null && now>=0)
        {
            if(!port.Director.WaveDue(now))return;
            port.Director.RecordWave(now);
        }
        else if(level.time<NextOpportunity)return;
        // Censo sólo al admitir una tanda: incluye cuerpos fuera de cámara,
        // revividos y referencias destruidas, sin recorrer el mapa cada tic.
        RefreshLiving(port);
        // No se acumulan oportunidades, tampoco después de cargar o viajar.
        NextOpportunity=level.time+CaelumReinforcementData.INTERVAL;Opportunities++;
        Admit(port);
    }

    void Opportunity(CaelumPortSiege port)
    {
        if(!Enabled || Stopped || Remaining==0)return;
        if(port.BattleResolved()){Stopped=true;return;}
        RefreshLiving(port);Opportunities++;Admit(port);
    }

    void Admit(CaelumPortSiege port)
    {
        let slots=port.AdmissionSlots();
        if(CaelumHouseHub.IsCity(port) && (slots==null || slots.Available(true)==0))return;
        if(Pending==0)
        {
            // Una partida anterior sobre el limite conserva todos sus actores.
            // Las plazas nuevas esperan a bajas reales; no se archiva ni borra nadie.
            if(Living>=CaelumFormationData.SIDE_CAPACITY || Remaining<=0)return;
            GroupStart=Successful;Pending=Min(Remaining,CaelumReinforcementData.GROUP_SIZE);
            for(int i=0;i<CaelumReinforcementData.GROUP_SIZE;i++)Placed[i]=i>=Pending;
        }
        for(int i=0;i<CaelumReinforcementData.GROUP_SIZE;i++)
        {
            if(Living>=CaelumReinforcementData.LIVING_CAP || (slots!=null && slots.Available(true)==0))break;
            if(!Placed[i] && Place(port,i) && slots!=null)slots.Raiders++;
        }
    }
}
