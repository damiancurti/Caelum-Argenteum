// #16: el comandante tiene identidad y derrota propias. Los campos heredados
// de navegación conservan el esquema del Zupay aceptado en las alcantarillas.
class CaelumPortCommander : CaelumZupayColossus
{
    mixin CaelumPaintedSprite;
    override void Tick()
    {
        RestorePaintedSprite(64);
        Super.Tick();
        ApplyPaintedSprite(64);
    }

    override bool IsSewerBoss() { return false; }

    override bool ShouldRetreat()
    {
        let port=SiegeCombatant!=null?CaelumPortSiege(SiegeCombatant.Encounter):null;
        if(port==null || !port.ChapterSiege)return Super.ShouldRetreat();
        // La victoria necesita una retirada física. Una herida no la inicia.
        return IsRetreatBoss() && port.ArmyBroken;
    }

    override bool IsRetreatBoss()
    {
        return SiegeCombatant != null && SiegeCombatant.Encounter != null
            && SiegeCombatant.Encounter.Boss == SiegeCombatant
            && SiegeCombatant.ExitNode != null;
    }

    override vector3 EscapePosition()
    {
        if(IsRetreatBoss() && CaelumBarracasData.IsCurrent())
            return CaelumBarracasRetreat.Destination(SiegeCombatant);
        if (IsRetreatBoss()) return SiegeCombatant.ExitNode.Pos;
        return Pos;
    }

    override void EscapeStep()
    {
        if(IsRetreatBoss() && CaelumBarracasData.IsCurrent())
        {
            // Mantener la cadencia, velocidad de huida y permisos de portones.
            // Solo la geometria nueva requiere seguir las calles hasta la salida.
            CaelumPortSiege.WalkTo(self,SewerEscapeTarget,EscapePosition());
            return;
        }
        Super.EscapeStep();
    }

    override double EscapeReach()
    {
        return IsRetreatBoss() ? SiegeCombatant.ExitNode.Radius : 0;
    }

    override bool ReachedEscape()
    {
        if (!IsRetreatBoss()) return false;
        let entry = SiegeCombatant;
        if (!entry.ExitNode.IsExit)
        {
            if (entry.ExitNode.NextNode != null) entry.ExitNode = entry.ExitNode.NextNode;
            return false;
        }
        entry.Encounter.ConfirmBossRetreat(entry);
        return entry.Exited;
    }
}

// Controlador local guardado con MAP03. No recrea población al cargar el hub.
class CaelumPortSiege : CaelumSiegeEncounter
{
    int FormationRevision;
    Array<CaelumFormation> FormationGroups;
    Array<CaelumPortDefender> Defenders;
    Array<CaelumCannon> Guns;
    Array<CaelumBreakableGate> Gates;
    Array<CaelumSiegeRouteNode> Exits;
    int RamReserveRevision;
    bool RamReserveReleased[3];
    Actor AttackingTarget[6];
    Actor DefendingTarget[6];
    int SetupRevision, SetupTick, Groups;
    bool UnvisitedCalendarPending;
    int TargetingRevision;
    // Sólo la revisión geométrica 3 tiene fase de paz y viviendas.
    bool SiegeStarted;
    bool ChapterSiege,ArmyBroken;

    void CheckChapterArmy()
    {
        if(!ChapterSiege || ArmyBroken || !RosterSealed || Boss==null || Victory)return;
        if(Reinforcements!=null && Reinforcements.Enabled
            && (Reinforcements.Remaining>0 || Reinforcements.Pending>0))return;
        // El registro del encuentro incluye las dotaciones y las reservas desplegadas.
        for(int i=0;i<Machines.Size();i++)
            if(Machines[i]==null || !Machines[i].ObjectiveNeutralized())return;
        for(int i=0;i<Attackers.Size();i++)
        {
            let entry=Attackers[i];
            if(entry==null || entry==Boss || entry.ConfirmedDead || entry.Exited)continue;
            if(entry.Body==null || (entry.Body.health>0 && !entry.Body.bFriendly))return;
        }
        ArmyBroken=true;
    }
    bool SubcaptainCreated;
    CaelumCompanionSubcaptain Subcaptain;
    CaelumMilitaryCommand Military;
    Array<Actor> ConstructedDefenses;

    void EnsureMilitary()
    {
        if(!SiegeStarted || !CaelumCityData.Enabled())return;
        if(Military==null)Military=new('CaelumMilitaryCommand');
        if(Military.Revision<CaelumMilitaryData.REVISION)Military.Initialize(self);
    }

    int LivingDefendingPopulation()
    {
        int living=0;
        for(int i=0;i<Defenders.Size();i++)if(Defenders[i]!=null && Defenders[i].health>0)living++;
        for(int i=0;i<Guns.Size();i++)if(Guns[i]!=null && Guns[i].health>0)
        {Guns[i].EnsureMachine();if(Guns[i].OwnerFaction>=0)living++;}
        for(int i=0;i<Machines.Size();i++)if(Machines[i] is 'CaelumBatteringRam' && Machines[i].health>0)
        {Machines[i].EnsureMachine();if(Machines[i].OwnerFaction>=0)living++;}
        for(int i=0;i<ConstructedDefenses.Size();i++)
            if(ConstructedDefenses[i]!=null && !ConstructedDefenses[i].bDestroyed && ConstructedDefenses[i].health>0)living++;
        // Solo al intentar el alta del subcapitan; planteles tipados y nueve identidades por jugador.
        for(int n=0;n<MAXPLAYERS;n++)
        {
            if(!playeringame[n])continue;
            let user=CaelumPlayer(players[n].mo);if(user==null)continue;
            if(user.health>0)living++;
            let party=CaelumCompanionParty.Get(user);if(party==null)continue;
            for(int i=0;i<party.Roster.Size();i++)
            {
                let bond=party.Roster[i];let body=bond.Body;
                if(body==null || body.bDestroyed || body.health<=0 || bond.Parked || !body.bFriendly)continue;
                bool registered=false;
                // Solo el subcapitan puede pertenecer tambien al registro militar.
                if(body is "CaelumPortDefender")
                    for(int d=0;d<Defenders.Size();d++)if(Defenders[d]==body){registered=true;break;}
                if(!registered)living++;
            }
        }
        return living;
    }

    CaelumSiegeSlots AdmissionSlots()
    {
        if(!CaelumHouseHub.IsCity(self))return null;
        if(AbsentBattle!=null && AbsentBattle.Busy && AbsentBattle.AwaySlots!=null)
            return AbsentBattle.AwaySlots;
        let population=CaelumPopulationState.Get();
        return population!=null ? population.SiegeSlots : null;
    }

    void EnsureSubcaptain()
    {
        if(!SiegeStarted || SubcaptainCreated || level.time%CaelumPortData.COMMAND_UPDATE_TICS!=0)return;
        for(int n=0;n<MAXPLAYERS;n++)
        {
            if(!playeringame[n])continue;
            let user=CaelumPlayer(players[n].mo);if(user==null || user.health<=0)continue;
            let party=CaelumCompanionParty.Get(user);
            if(party!=null && party.Find(8)!=null){SubcaptainCreated=true;return;}
            let slots=AdmissionSlots();
            if(CaelumHouseHub.IsCity(self) && (slots==null || slots.Available(false)==0))return;
            if(LivingDefendingPopulation()>=CaelumFormationData.SIDE_CAPACITY)return;
            let defaults=GetDefaultByType("CaelumPlayer");
            let place=CaelumSummoning.FindPlace(user,user.Pos,CaelumConstants.PALOMO_MERCHANT_SESSION_DISTANCE,defaults.Radius,CaelumPortData.DEFENDER_HEIGHT);
            if(!place.Found)return;
            Subcaptain=CaelumCompanionSubcaptain(Spawn("CaelumCompanionSubcaptain",place.Point,NO_REPLACE));
            if(Subcaptain==null)return;
            if(slots!=null)slots.Guards++;
            Subcaptain.Port=self;Subcaptain.Station=place.Point;Defenders.Push(Subcaptain);SubcaptainCreated=true;
            if(Director!=null)Director.RegisterDefender(Subcaptain);
            if(Military!=null)Military.Register(Subcaptain);
            return;
        }
    }
    int InteriorDoorRevision;
    int RentalAgentRevision;
    CaelumRentalAgent RentalAgent;
    Array<CaelumPortDefender> CityPathQueue;
    Array<CaelumSiegeCombatant> FrontPathQueue;
    bool FrontPathTurn;
    CaelumSiegeReinforcements Reinforcements;
    CaelumBattleDirector Director;

    void EnsureDirector(double civil=-1)
    {
        // Una revisión vigente no necesita resolver otra vez reloj ni registros.
        if(Director!=null && Director.Revision>=CaelumBattleData.REVISION)
        {CaelumBattleConsequences.Initialize(self);return;}
        if(!CaelumCityData.Enabled())return;
        if(civil<0)civil=CaelumBattleDirector.CivilNow(self);
        if(Director==null)Director=new('CaelumBattleDirector');
        Director.Initialize(self,civil);
        CaelumBattleConsequences.Initialize(self);
    }

    void ObserveBattle(double civil=-1)
    {
        if(civil<0)civil=CaelumBattleDirector.CivilNow(self);
        EnsureDirector(civil);
        if(Director!=null)Director.Observe(civil);
        CaelumBattleConsequences.Observe(self,civil);
    }

    bool BattleResolved(){return Victory || (Director!=null && Director.Resolved());}

    override bool AllowLateRegistration()
    { return Reinforcements!=null && Reinforcements.Enabled && !Victory && Reinforcements.Registering; }

    void EnsureReinforcements(bool fresh=false)
    {
        if(Reinforcements==null)Reinforcements=new("CaelumSiegeReinforcements");
        Reinforcements.Initialize(self,fresh);
        CaelumBattleTactics.ApplyPreparation(self);
    }
    bool CommandDirty, Aftermath;
    bool HighDensity;
    Array<Actor> TargetCandidates;
    int CandidateTic;
    bool CandidatesValid;

    static CaelumPortSiege Get()
    {
        let registry = CaelumSiegeEvents(EventHandler.Find("CaelumSiegeEvents"));
        return registry != null ? registry.PortEncounter() : null;
    }

    CaelumSiegeCombatant AddDemon(vector3 position, int lane)
    {
        let body=CaelumMandinga(Spawn("CaelumMandinga",position,NO_REPLACE));
        let entry=RegisterAttacker(body);
        if(entry!=null){entry.Lane=lane;entry.ExitNode=Exits[lane];if(CaelumBarracasData.IsCurrent())CaelumBarracasMarch.Pending(entry);}
        return entry;
    }

    int LivingHostilePopulation()
    {
        int result=0;
        for(int i=0;i<Attackers.Size();i++)
        {
            let entry=Attackers[i];let body=entry!=null ? entry.Body : null;
            if(body!=null && !body.bDestroyed && body.health>0 && !body.bFriendly && !entry.Exited)result++;
        }
        // Las dotaciones ya estan en Attackers; las maquinas se cuentan una vez.
        for(int i=0;i<Machines.Size();i++)
            if(Machines[i]!=null && !Machines[i].bDestroyed && Machines[i].health>0)
            {Machines[i].EnsureMachine();if(Machines[i].OwnerFaction<0)result++;}
        return result;
    }

    void Deploy(bool attackOnly=false,double civil=-1)
    {
        bool city=CaelumCityData.Enabled();
        bool peaceful=city && !attackOnly;
        bool separateHomes=CaelumHouseHub.IsCity(self);
        let slots=AdmissionSlots();
        // Si no cabe el comandante, reintentar la apertura completa en otro tic.
        if(!peaceful && separateHomes && (slots==null || slots.Available(true)==0))return;
        EnsureReinforcements(true);
        bool revised=CaelumBarracasData.IsCurrent();
        if(revised && !attackOnly)CaelumBarracasAssault.PrepareGates(self);
        // La revisión se confirma una vez, antes del sellado y activación.
        for(int lane=0;lane<6;lane++)
        {
            if(revised)
            {
                if(!peaceful)CaelumBarracasAssault.AddRam(self,lane);
                continue;
            }
            double x=CaelumPortData.GateX(lane);
            if(!attackOnly)
            {
                let exitNode=CaelumSiegeRouteNode(Spawn("CaelumSiegeRouteNode",(x,CaelumPortData.ExitY(),0)));
                exitNode.IsExit=true;exitNode.A_SetSize(CaelumPortData.ROUTE_RADIUS,1);Exits.Push(exitNode);
                let gate=CaelumBreakableGate(Spawn("CaelumBreakableGate",(x,CaelumPortData.GateY(),0)));
                gate.args[1]=lane%3;gate.args[2]=1;gate.InitializeGate();Gates.Push(gate);
            }
            if(peaceful)continue;
            let gate=Gates[lane];
            let ram=CaelumBatteringRam(Spawn("CaelumBatteringRam",(x,CaelumPortData.RamY(),0)));
            ram.Angle=CaelumPortData.AttackAngle();ram.Large=lane==5;ram.InitializeRam();RegisterMachine(ram);
            for(int crew=0;crew<ram.RequiredCrew;crew++)
            {
                vector3 offset=((crew%2==0 ? -1 : 1)*CaelumRamData.TRIAL_CREW_SIDE*ram.SizeFactor,
                    ((crew/2)-(ram.RequiredCrew/2-1)/2.0)*CaelumRamData.TRIAL_CREW_STEP,0);
                if(Reinforcements.Enabled)Reinforcements.QueueCrew(ram,ram.Pos+offset,offset,lane);
                else { let entry=AddDemon(ram.Pos+offset,lane);entry.CrewOffset=offset;ram.AssignCrew(entry); }
            }
            ram.SetRoute(gate,CaelumPortData.AttackAngle());
            ram.AddRoutePoint((x,CaelumPortData.GateY()+CaelumPortData.OutsideSign()*CaelumRamData.TRIAL_CONTACT_DISTANCE*ram.SizeFactor,0));
        }
        if(!revised && !attackOnly && CaelumPortData.IsSouth())for(int extra=0;extra<2;extra++)
        {
            let gate=CaelumBreakableGate(Spawn("CaelumBreakableGate",CaelumPortData.ExtraGate(extra)));
            gate.Angle=CaelumPortData.ExtraGateAngle(extra);gate.args[1]=1;gate.args[2]=1;
            gate.InitializeGate();Gates.Push(gate);
        }
        for(int gunIndex=0;gunIndex<CaelumPortData.GunCount();gunIndex++)
        {
            bool defending=gunIndex>=6;
            if(attackOnly && defending)continue;
            if(peaceful && !defending){Guns.Push(null);continue;}
            int lane=defending ? (gunIndex-6)/2 : gunIndex;
            vector3 spot=CaelumPortData.GunPosition(gunIndex);
            if(CaelumPortData.IsSouth())lane=revised && !defending?gunIndex:NearestLaneAt(spot);
            let gun=CaelumCannon(Spawn("CaelumCannon",spot));
            gun.Angle=CaelumPortData.GunAngle(gunIndex);gun.InitializeCannon(defending);gun.UnlimitedAmmunition=true;
            if(!defending)RegisterMachine(gun);
            if(attackOnly)Guns[gunIndex]=gun;else Guns.Push(gun);
            for(int crew=0;crew<CaelumCannonData.CREW;crew++)
            {
                vector3 station=spot+CaelumPortData.OperatorOffset(gunIndex,crew);
                if(defending)
                {
                    if(separateHomes)continue;
                    int identity=Defenders.Size();
                    let soldier=CaelumPortDefender(Spawn("CaelumPortDefender",city ? CaelumCityData.HomePosition(identity) : station));
                    soldier.Port=self;soldier.Gun=gun;soldier.Station=station;soldier.Lane=lane;
                    if(city)soldier.AssignHome(identity);
                    Defenders.Push(soldier);gun.AssignOperator(soldier);
                }
                else
                {
                    vector3 arrival=revised?CaelumBarracasMarchData.GunCrewStart(lane,crew):station;
                    if(Reinforcements.Enabled)Reinforcements.QueueCrew(gun,arrival,station-spot,lane);
                    else { let entry=AddDemon(arrival,lane);entry.CrewOffset=station-spot;gun.AssignOperator(entry.Body); }
                }
            }
        }
        int infantry=0;
        int hostileSlots=Max(0,CaelumFormationData.SIDE_CAPACITY-LivingHostilePopulation()-1);
        while(!peaceful && !Reinforcements.Enabled && Attackers.Size()<CaelumPortData.MandingaCount()
            && hostileSlots>0)
        {
            vector3 spot=CaelumPortData.FormationPosition(infantry);
            if(AddDemon(spot,NearestLaneAt(spot))!=null)hostileSlots--;
            infantry++;
        }
        int guard=0;
        while(!separateHomes && !attackOnly && Defenders.Size()<CaelumPortData.DefenderCount())
        {
            int lane=guard%6;
            vector3 station=city ? CaelumCityData.GuardStation(guard) : CaelumPortData.GuardPosition(guard);
            int identity=Defenders.Size();
            let soldier=CaelumPortDefender(Spawn("CaelumPortDefender",city ? CaelumCityData.HomePosition(identity) : station));
            if(city)soldier.AssignHome(identity);
            soldier.Port=self;soldier.Lane=lane;soldier.Station=station;Defenders.Push(soldier);guard++;
        }
        SetupRevision=city ? CaelumCityData.LAYOUT_REVISION : int(CaelumPortData.LayoutRevision());SetupTick=level.time;
        if(separateHomes && !attackOnly)CaelumHouseResidents.Get(true).PrepareCity(self);
        if(peaceful)
        {
            Console.Printf("CITY133 housed=%d attackers=0 revision=%d",Defenders.Size(),SetupRevision);
            return;
        }
        SiegeStarted=true;
        EnsureDirector(civil);
        if(Director!=null)Director.ObserveStart(civil>=0?civil:CaelumBattleDirector.CivilNow(self));
        if(separateHomes)CaelumHouseResidents.Get(true).BeginDeployment(self,civil);
        let commander=CaelumPortCommander(Spawn("CaelumPortCommander",CaelumPortData.BossPosition()));
        ChapterSiege=CaelumChapter.Active()!=null && level.MapName=="MAP03";
        if(ChapterSiege && commander!=null)commander.bBuddha=true;
        Boss=RegisterAttacker(commander);Boss.Lane=NearestLaneAt(commander.Pos);Boss.ExitNode=Exits[Boss.Lane];
        if(slots!=null)slots.Raiders++;
        if(revised)CaelumBarracasMarch.Pending(Boss);
        if(Reinforcements.Enabled)Reinforcements.Tick(self);
        else { Reinforcements.Successful=Attackers.Size()-1;Reinforcements.RefreshLiving(self); }
        Console.Printf("PORT16 deployed Mandingas=%d commander=1 defenders=%d hostileMachines=%d guns=%d",Attackers.Size()-1,Defenders.Size(),Machines.Size(),Guns.Size());
    }

    static int NearestLane(double x)
    {
        int result=0;
        for(int lane=1;lane<6;lane++)if(Abs(x-CaelumPortData.GateX(lane))<Abs(x-CaelumPortData.GateX(result)))result=lane;
        return result;
    }

    static int NearestLaneAt(vector3 point)
    {return CaelumBarracasData.IsCurrent()?CaelumBarracasAssault.NearestLane(point):NearestLane(point.X);}

    static vector3 LaneGate(int lane)
    {return CaelumBarracasData.IsCurrent()?CaelumBarracasAssault.GateForLane(lane):(CaelumPortData.GateX(lane),CaelumPortData.GateY(),0);}

    bool ActiveEntry(CaelumSiegeCombatant entry)
    {
        return entry!=null && !entry.ConfirmedDead && !entry.Exited && !entry.Withdrawing
            && entry.Body!=null && entry.Body.health>0 && !entry.Body.bFriendly
            && !(entry==Boss && CaelumPortCommander(entry.Body).SewerFleeing);
    }

    void ElectCommands()
    {
        CommandDirty=false;
        // El registro del encuentro es la unica fuente. Un grupo valido no se
        // vuelve a disolver por cambiar de posicion ni por cargar la partida.
        for(int i=FormationGroups.Size()-1;i>=0;i--)
        {
            let group=FormationGroups[i];group.CommandOwner=self;group.PulseReady=false;group.Refresh();
            if(group.Members.Size()==0)
            {if(group.ClearanceProbe!=null)group.ClearanceProbe.Destroy();FormationGroups.Delete(i);}
        }
        for(int seed=0;seed<Attackers.Size();seed++)
        {
            let first=Attackers[seed];
            if(first==null)continue;
            if(!ActiveEntry(first))
            {CaelumTargetSubscriptions.Unwatch(first);first.CommandGroup=-1;first.CommandLeader=null;continue;}
            if(!ActiveEntry(first) || CaelumRedemption.PreviouslyRaised(first.Body) || first.Body.Formation!=null)continue;
            CaelumFormation group=null;
            for(int i=0;i<FormationGroups.Size();i++)
            {
                let existing=FormationGroups[i];
                if(existing.Retreat || existing.Leader==null || existing.Members.Size()>=existing.Capacity)continue;
                let leader=existing.Leader.Body;
                if(CaelumBarracasData.IsCurrent() && leader.SiegeCombatant.Lane/2!=first.Lane/2)continue;
                if(leader.Distance3D(first.Body)<=CaelumPortData.COMMAND_LINK_RADIUS && leader.CheckSight(first.Body))
                {group=existing;break;}
            }
            if(group==null)
            {group=new("CaelumFormation");group.Initialize();group.CommandOwner=self;group.Heading=CaelumPortData.AttackAngle();FormationGroups.Push(group);}
            group.Add(first.Body,CaelumFormation.RoleFor(first.Body),first.CommandPriority);
            // Solo al admitir miembros: consulta local acotada por los cien
            // integrantes. No hay censo por cada soldado ni por cada tic.
            for(int head=0;head<group.Members.Size() && group.Members.Size()<group.Capacity;head++)
            {
                let body=group.Members[head].Body;
                let neighbors=BlockThingsIterator.Create(body,CaelumPortData.COMMAND_LINK_RADIUS);
                while(group.Members.Size()<group.Capacity && neighbors.Next())
                {
                    let other=CaelumCombatActor(neighbors.thing);
                    if(other==null || other.Formation!=null || other.SiegeCombatant==null
                        || other.SiegeCombatant.Encounter!=self || !ActiveEntry(other.SiegeCombatant)
                        || CaelumRedemption.PreviouslyRaised(other))continue;
                    if(body.Distance3D(other)>CaelumPortData.COMMAND_LINK_RADIUS || !body.CheckSight(other))continue;
                    if(CaelumBarracasData.IsCurrent() && first.Lane/2!=other.SiegeCombatant.Lane/2)continue;
                    group.Add(other,CaelumFormation.RoleFor(other),other.SiegeCombatant.CommandPriority);
                }
            }
            group.Elect();group.Layout();
        }
        Groups=FormationGroups.Size();
        for(int index=0;index<FormationGroups.Size();index++)
        {
            let group=FormationGroups[index];if(group.Leader==null)continue;
            let leader=group.Leader.Body.SiegeCombatant;
            if(leader.GroupCandidates==null)leader.GroupCandidates=new("CaelumCommandCandidates");
            leader.GroupCandidates.Members.Clear();leader.GroupCandidates.Ready=false;
            for(int i=0;i<group.Members.Size();i++)
            {
                let member=group.Members[i];let entry=member.Body.SiegeCombatant;
                group.SetRole(member,CaelumFormation.RoleFor(member.Body));
                entry.CommandGroup=index;entry.CommandLeader=leader;
                leader.GroupCandidates.Members.Push(entry);
                if(entry!=leader)CaelumTargetSubscriptions.Unwatch(entry);
            }
            group.Layout();
        }
        FormationRevision=CaelumFormationData.REVISION;
    }

    void RefreshTargets()
    {
        for(int lane=0;lane<6;lane++)
        {
            AttackingTarget[lane]=null;DefendingTarget[lane]=null;
            vector3 gate=LaneGate(lane);
            double best=1e30;
            for(int i=0;i<Defenders.Size();i++)
            {
                let soldier=Defenders[i];if(soldier==null || soldier.health<=0)continue;
                double distance=(soldier.Pos-gate).Length();
                if(distance<best){best=distance;AttackingTarget[lane]=soldier;}
            }
            best=1e30;
            for(int i=0;i<Attackers.Size();i++)
            {
                let entry=Attackers[i];if(!ActiveEntry(entry))continue;
                double distance=(entry.Body.Pos-gate).Length();
                if(distance<best){best=distance;DefendingTarget[lane]=entry.Body;}
            }
        }
    }

    void EnsureTargetingRevision()
    {
        if(TargetingRevision>=4)return;
        // Sólo se reconstruye la percepción derivada; se conservan las
        // identidades, los puestos, las bajas y los mandos guardados.
        ResetPerception();CommandDirty=true;
        TargetingRevision=4;
    }

    void ResetPerception()
    {
        for(int i=0;i<Attackers.Size();i++)
        {
            let entry=Attackers[i];
            entry.CombatTarget=null;entry.TargetRefreshTic=0;
            CaelumTargetSubscriptions.Unwatch(entry);
            entry.SharedTarget=null;entry.SharedTargetValid=false;entry.SharedTargetWasPresent=false;
            entry.NextSharedTargetTic=0;
            if(entry.Body!=null && entry.Body.VisualEvidence!=null)entry.Body.VisualEvidence.SiegeWork=null;
            if(entry.GroupCandidates!=null)
            {
                entry.GroupCandidates.Spot=null;
                entry.GroupCandidates.LeftScout=null;entry.GroupCandidates.RightScout=null;
                entry.GroupCandidates.NextScoutTic=0;
            }
        }
        CandidatesValid=false;TargetCandidates.Clear();
        for(int i=0;i<Guns.Size();i++)if(Guns[i]!=null)Guns[i].NextTargetQuery=0;
    }

    void RefreshDensity()
    {
        EnsureTargetingRevision();
        let population=CaelumPopulationState.Get();
        bool active=population!=null && population.HighDensity;
        if(active==HighDensity)return;
        HighDensity=active;ResetPerception();CommandDirty=true;
    }

    void RefreshCandidates()
    {
        if(CandidatesValid && CandidateTic==level.time)return;
        TargetCandidates.Clear();
        for(int p=0;p<MAXPLAYERS;p++)
        {
            let candidate=playeringame[p] ? players[p].mo : null;
            if(candidate!=null && candidate.health>0 && candidate.bShootable)
                TargetCandidates.Push(candidate);
        }
        for(int i=0;i<Defenders.Size();i++)
        {
            let candidate=Defenders[i];
            if(candidate!=null && candidate.health>0 && candidate.bShootable)
                TargetCandidates.Push(candidate);
        }
        CandidateTic=level.time;CandidatesValid=true;
    }

    Actor LeaderTarget(CaelumSiegeCombatant leader)
    {
        let victim=CaelumVisualPerception.Candidate(leader.Body);
        leader.CombatTarget=victim;
        return victim;
    }

    void UpdateSharedTarget(CaelumSiegeCombatant leader)
    {
        CaelumTargetSubscriptions.Unwatch(leader);
        leader.SharedTarget=LeaderTarget(leader);
        leader.SharedTargetWasPresent=leader.SharedTarget!=null;
        leader.SharedTargetValid=true;
        // Se consulta al actuar un miembro; no se mantiene una segunda agenda
        // que haga pensar también a grupos sin actividad de combate.
        int period=CaelumConstants.ACTOR_MAINTENANCE_TICS;
        int phase=Max(0,leader.CommandGroup)*period/Max(1,Groups);
        leader.NextSharedTargetTic=level.time+1+(phase-(level.time+1)%period+period)%period;
        CaelumTargetSubscriptions.Watch(leader);
    }

    Actor AttackerTarget(CaelumSiegeCombatant entry)
    {
        if(!HighDensity)return IndividualAttackerTarget(entry);
        let leader=entry.CommandLeader;
        if(leader==null || !ActiveEntry(leader))leader=entry;
        if(leader.SharedTargetWasPresent && (leader.SharedTarget==null
            || leader.SharedTarget.health<=0 || !leader.SharedTarget.bShootable))leader.SharedTargetValid=false;
        if(!leader.SharedTargetValid || level.time>=leader.NextSharedTargetTic)
            UpdateSharedTarget(leader);
        else CaelumTargetSubscriptions.Watch(leader);
        let victim=leader.SharedTarget;
        // La cache solo ahorra candidatos; la vision y las ordenes audibles
        // privadas siguen siendo obligatorias para autorizar el combate.
        let perceived=CaelumSiegeWork.Sample(entry.Body,null,leader,victim);
        if(perceived==null)perceived=CaelumVisualPerception.SearchGoal(entry.Body);
        return perceived;
    }

    Actor IndividualAttackerTarget(CaelumSiegeCombatant entry)
    {
        EnsureTargetingRevision();
        let victim=CaelumVisualPerception.Acquire(entry.Body);
        entry.CombatTarget=victim;
        if(victim==null)victim=CaelumVisualPerception.SearchGoal(entry.Body);
        return victim;
    }

    CaelumSiegeCombatant NearestReserve(vector3 station)
    {
        CaelumSiegeCombatant chosen;double best=1e30;
        for(int i=0;i<Attackers.Size();i++)
        {
            let e=Attackers[i];
            if(e==Boss || !ActiveEntry(e) || e.CrewMachine!=null || !(e.Body is "CaelumMandinga"))continue;
            double distance=(e.Body.Pos-station).Length();
            if(distance<best){chosen=e;best=distance;}
        }
        return chosen;
    }

    void RefillCrews()
    {
        // Sólo las bajas liberan puestos. Un tripulante vivo que se alejó
        // conserva su asignación; las máquinas neutralizadas no se reactivan.
        for(int i=0;i<Machines.Size();i++)
        {
            let ram=CaelumBatteringRam(Machines[i]);if(ram==null || ram.Neutralized || ram.OwnerFaction>=0)continue;
            for(int slot=0;slot<ram.Crew.Size();slot++)
            {
                let old=ram.Crew[slot];
                if(old!=null && !old.ConfirmedDead && old.Body!=null && old.Body.health>0)continue;
                vector3 offset=((slot%2==0 ? -1 : 1)*CaelumRamData.TRIAL_CREW_SIDE*ram.SizeFactor,
                    ((slot/2)-(ram.RequiredCrew/2-1)/2.0)*CaelumRamData.TRIAL_CREW_STEP,0);
                vector3 station=ram.CrewLayoutRevision>0?ram.CrewPosition(slot):ram.Pos+offset;
                let replacement=NearestReserve(station);
                if(replacement!=null && ram.AssignCrew(replacement))
                {replacement.CrewOffset=offset;replacement.Lane=CaelumBarracasData.IsCurrent()?ram.RegistryIndex:NearestLaneAt(ram.Pos);}
            }
        }
        for(int i=0;i<Guns.Size();i++)
        {
            let gun=Guns[i];if(gun==null || gun.Neutralized || gun.Captured)continue;
            for(int slot=0;slot<gun.Operators.Size();slot++)
            {
                if(gun.Operators[slot]!=null && gun.Operators[slot].health>0)continue;
                vector3 offset=CaelumPortData.OperatorOffset(i,slot);
                if(!gun.Defending)
                {
                    let replacement=NearestReserve(gun.Pos+offset);
                    if(replacement!=null && gun.AssignOperator(replacement.Body))
                    {replacement.CrewOffset=offset;replacement.Lane=CaelumBarracasData.IsCurrent() && i<6?i:NearestLaneAt(gun.Pos);}
                }
                else
                {
                    CaelumPortDefender chosen;double best=1e30;
                    // En la ciudad nueva, la distancia se mide hasta el acceso
                    // físico: estar bajo un cañón no permite atravesar su muro.
                    vector3 approach=CaelumPortData.IsSouth() ? CaelumPortData.CrewRoutePoint(i-6,0) : gun.Pos+offset;
                    for(int d=0;d<Defenders.Size();d++)
                    {
                        let soldier=Defenders[d];if(soldier==null || soldier.health<=0 || !soldier.bFriendly || soldier.Gun!=null)continue;
                        double distance=(soldier.Pos-approach).Length();
                        if(distance<best){chosen=soldier;best=distance;}
                    }
                    if(chosen!=null && gun.AssignOperator(chosen))
                    {chosen.Gun=gun;chosen.Station=gun.Pos+offset;chosen.Lane=NearestLaneAt(gun.Pos);chosen.BeginCrewRoute(i-6);}
                }
            }
        }
    }

    static double PhysicalCost(CaelumCombatActor body)
    {
        let soldier=CaelumPortDefender(body);
        if(soldier!=null)return CaelumWeaponCatalogue.GetPrimaryAirCost(soldier.Carbine!=null && soldier.Carbine.Held
            ? CaelumConstants.CATALOGUE_WEAPON_CARBINE : CaelumConstants.CATALOGUE_WEAPON_SWORD);
        if(body is "CaelumZupayColossus")return CaelumAttackRules.SlamAir();
        return CaelumWeaponCatalogue.GetPrimaryAirCost(CaelumConstants.CATALOGUE_WEAPON_MACHETE);
    }

    static bool IgnoreAttackResourceLimits(CaelumCombatActor body)
    {
        // Conserva la consulta diagnóstica antigua; la excepción fue retirada.
        return false;
    }

    Actor CannonTarget(CaelumCannon gun)
    {
        Actor chosen;bool chosenCrew=false;double best=1e30;
        double range=gun.ObservationRadius();
        if(range<=0)return null;
        let nearby=BlockThingsIterator.Create(gun,range);
        while(nearby.Next())
        {
            let candidate=nearby.thing;
            if(!gun.EligibleTarget(candidate) || !CaelumVisualPerception.Living(candidate))continue;
            let npc=CaelumCombatActor(candidate);
            let soldier=CaelumPortDefender(candidate);
            bool crew=(soldier!=null && soldier.Gun!=null)
                || (npc!=null && npc.SiegeCombatant!=null && npc.SiegeCombatant.CrewMachine!=null
                    && !npc.SiegeCombatant.CrewMachine.Neutralized);
            double distance=gun.Distance3D(candidate);
            if(chosen!=null && ((!crew && chosenCrew) || (crew==chosenCrew && distance>=best)))continue;
            if(!gun.OperatorsSee(candidate) || gun.Barrel==null || !gun.Barrel.CheckSight(candidate))continue;
            chosen=candidate;chosenCrew=crew;best=distance;
        }
        let population=CaelumPopulationState.Get();
        if(population!=null && !gun.Defending)for(int i=0;i<population.UnlinkedGuards.Size();i++)
        {
            let entry=population.UnlinkedGuards[i];let candidate=entry!=null ? entry.Body : null;
            if(!gun.EligibleTarget(candidate) || !CaelumVisualPerception.Living(candidate))continue;
            let soldier=CaelumPortDefender(candidate);bool crew=soldier!=null && soldier.Gun!=null;
            double distance=gun.Distance3D(candidate);
            if(chosen!=null && ((!crew && chosenCrew) || (crew==chosenCrew && distance>=best)))continue;
            if(!gun.OperatorsSee(candidate) || gun.Barrel==null || !gun.Barrel.CheckSight(candidate))continue;
            chosen=candidate;chosenCrew=crew;best=distance;
        }
        return gun.OperatorsIdentify(chosen) ? chosen : null;
    }

    void OrderGuns()
    {
        for(int i=0;i<Guns.Size();i++)
        {
            let gun=Guns[i];if(gun==null || !gun.Operational() || !gun.Armed || gun.Captured)continue;
            if(gun.Phase!=CaelumCannon.LOADED)continue;
            if(gun.Requested && gun.EligibleTarget(gun.IntendedTarget))continue;
            if(HighDensity && level.time<gun.NextTargetQuery)continue;
            gun.CancelShot();let victim=CannonTarget(gun);
            if(victim==null)
            {
                if(HighDensity)gun.NextTargetQuery=level.time+CaelumPortData.TARGET_UPDATE_TICS;
                continue;
            }
            gun.NextTargetQuery=0;
            vector3 point=victim.Pos+(0,0,victim.Height/2);
            if(victim is "CaelumBreakableGate")point.Z=victim.Pos.Z+CaelumCannonData.PIVOT_Z;
            gun.RequestShot(point,victim);
        }
    }

    static CaelumBatteringRam CrewRam(CaelumCombatActor body)
    {
        let movingRam=body.SiegeCombatant!=null?CaelumBatteringRam(body.SiegeCombatant.CrewMachine):null;
        if(movingRam==null && body is 'CaelumPortDefender')
        {
            let bond=CaelumMachineOperator.Find(body);
            if(bond!=null)movingRam=CaelumBatteringRam(bond.Machine);
        }
        return movingRam;
    }

    static void WalkTo(CaelumCombatActor body, Actor goal, vector3 point)
    {
        let soldier=CaelumPortDefender(body);
        let movingRam=CrewRam(body);
        let entry=body.SiegeCombatant;
        let commander=CaelumPortCommander(body);
        bool withdrawing=entry!=null && (entry.Withdrawing || (commander!=null && commander.SewerFleeing));
        bool ramCrew=movingRam!=null && movingRam.CrewLayoutRevision>0 && !withdrawing;
        bool frontRoute=CaelumBarracasData.IsCurrent() && entry!=null && entry.Encounter==CaelumPortSiege.Get() && !ramCrew;
        if((ramCrew || frontRoute) && !withdrawing && !body.InStateSequence(body.CurState,body.SeeState))
        {body.SetState(body.SeeState);return;}
        vector3 originalPoint=point;
        vector3 groundApproach=body.Pos;
        bool followsCrew=soldier!=null && soldier.HomeRevision>0 && soldier.FollowingCrewRoute;
        if(followsCrew)
            groundApproach=CaelumCityRoutes.Point(soldier.HomeIdentity,CaelumCityRoutes.Count(soldier.HomeIdentity)-1);
        bool crewGround=followsCrew && body.FloorZ<=groundApproach.Z;
        bool cityRoute=soldier!=null && soldier.HomeRevision>0 && (!soldier.DeploymentComplete || soldier.ReturningFromYield || crewGround
            || (soldier.MilitaryMoving && soldier.MilitaryCrewStep<0));
        if(cityRoute)
        {
            if(crewGround)soldier.RequestApproachPassage(groundApproach);
            if(soldier.CityNavigation==null)soldier.CityNavigation=new("CaelumCityNavigation");
            vector2 next=soldier.CityNavigation.Next(soldier,point);point.X=next.X;point.Y=next.Y;
        }
        else if(frontRoute)
        {
            if(entry.FrontNavigation==null)entry.FrontNavigation=new('CaelumCityNavigation');
            vector2 next=entry.FrontNavigation.NextFor(body,point);point.X=next.X;point.Y=next.Y;
        }
        goal.SetOrigin(point,false);body.target=goal;body.LastEnemy=null;
        if(frontRoute || ramCrew || (soldier!=null && (soldier.MilitaryMoving || soldier.FollowingCrewRoute || soldier.ReturningFromYield || (soldier.HomeRevision>0 && !soldier.DeploymentComplete))))
        {
            // La dotacion nueva apunta cada paso al puesto movil: A_Chase solo
            // conserva un desvio cuando la colision impide el avance directo.
            // Los relevos siguen cada escalón con colisión nativa, a la misma
            // velocidad y cadencia del estado See. No se modifica Z ni se salta
            // un obstáculo; A_Chase conserva el desvío cuando el paso se bloquea.
            vector2 delta=point.XY-body.Pos.XY;
            if(delta.Length()>0)
            {
                body.Angle=VectorAngle(delta.X,delta.Y);
                vector2 step=delta.Unit()*Min(body.Speed,delta.Length());
                bool groundStep=true;
                if(cityRoute || frontRoute)
                {
                    FCheckPosition fit;
                    groundStep=body.CheckPosition(body.Pos.XY+step,false,fit)
                        && fit.floorz<=Max(originalPoint.Z,body.FloorZ);
                }
                if(groundStep && body.ThermalTryMove(body.Pos.XY+step))return;
                Actor obstruction=body.BlockingMobj;
                let stopped=CaelumPortDefender(obstruction);
                if(cityRoute)
                {
                    if(stopped!=null)stopped.RequestFormationPassage(soldier.YieldFor!=null ? soldier.YieldFor : soldier);
                    soldier.CityNavigation.Request(soldier,originalPoint);
                    return;
                }
                if(frontRoute)
                {
                    if(withdrawing && CaelumBarracasRetreat.FollowQueue(entry,originalPoint))return;
                    entry.FrontNavigation.RequestFront(entry,originalPoint);return;
                }
            }
            // En las calles, conservar un rumbo de esquiva indefinidamente
            // hace alejarse al último ocupante cuando otro cruza su waypoint.
            // La ruta de escaleras aceptada conserva su cadencia original.
            int flags=CHF_DONTLOOKALLAROUND;
            if(frontRoute || ramCrew || soldier.HomeRevision==0 || soldier.DeploymentComplete)flags|=CHF_NORANDOMTURN|CHF_NOPOSTATTACKTURN;
            body.ThermalChase(null,null,flags);
            return;
        }
        body.ThermalChase(null,null,CHF_DONTLOOKALLAROUND);
    }

    static bool Pulse(CaelumCombatActor body)
    {
        // La baja ya fue registrada; no devolver resucitados a órdenes históricas.
        if(CaelumRedemption.PreviouslyRaised(body))return false;
        let soldier=CaelumPortDefender(body);
        let entry=body.SiegeCombatant;
        // El menú nativo no pausa el mundo; sólo este guardia detiene su ruta.
        if(soldier!=null && soldier.bInConversation)return true;
        if(soldier!=null && soldier.HomeRevision>0 && CaelumHouseHubData.HouseForMap(level.MapName)>=0
            && !CaelumCityWorld.SiegeDue()){CaelumHousekeepingWork.Drive(soldier);return true;}
        if(soldier!=null && soldier.HomeRevision>0 && soldier.Port!=null && !soldier.Port.SiegeStarted)return true;
        CaelumPortSiege port=soldier!=null ? soldier.Port : entry!=null ? CaelumPortSiege(entry.Encounter) : null;
        if(port==null || !port.RosterSealed)return false;
        if(body.PulseResourceRecovery())return true;
        if(body.health<=0 || body.ForcedSleepTics>0 || body.CombatLucidityPhysicalStunRemaining>0)return true;
        let military=CaelumMilitaryGroup.Find(soldier);
        if(military!=null && military.Withdraw(soldier))return true;
        if(soldier!=null && soldier.ReturningFromYield)
        {
            Actor threat=CaelumSiegeWork.Guard(soldier);
            bool immediate=threat!=null && threat.health>0 && soldier.Distance2D(threat)<=soldier.MeleeRange+threat.Radius && soldier.CheckSight(threat);
            if(!port.Victory && !immediate && soldier.Carbine!=null && soldier.Carbine.Attack(soldier,threat))return true;
            if(!immediate && soldier.FormationPassage())return true;
        }
        if(soldier!=null && soldier.HomeRevision>0 && !soldier.DeploymentComplete)
        {
            Actor threat=CaelumSiegeWork.Guard(soldier);
            bool immediate=threat!=null && threat.health>0 && soldier.Distance2D(threat)<=soldier.MeleeRange+threat.Radius && soldier.CheckSight(threat);
            if(soldier.Carbine!=null)soldier.Carbine.Select(!immediate);
            if(!port.Victory && !immediate && soldier.Carbine!=null && soldier.Carbine.Attack(soldier,threat))return true;
            if(!immediate && soldier.AdvanceDeployment())return true;
        }
        bool playerCrew=CaelumMachineOwnership.HasPost(soldier);
        if(port.Victory && !playerCrew && (military==null || soldier.MilitaryOrderKind==CaelumMilitaryData.NONE))
        {
            // Ganar antes de llegar no cancela la salida física ni deja a los
            // operadores a mitad de la escalera. Los cañones siguen desarmados.
            if(soldier!=null && soldier.HomeRevision>0 && soldier.FollowingCrewRoute)
            {
                vector3 point=soldier.CrewPost();
                if(soldier.FollowingCrewRoute)
                {
                    if(soldier.NavigationTarget==null)soldier.NavigationTarget=Actor.Spawn("CaelumSewerEscapeTarget",point);
                    WalkTo(soldier,soldier.NavigationTarget,point);return true;
                }
            }
            body.target=null;return true;
        }
        Actor victim;Actor goal;vector3 post;bool hasPost=false;
        if(soldier!=null)
        {
            if(soldier.Gun!=null && CaelumPortData.IsSouth() && !soldier.FollowingCrewRoute
                && Abs(soldier.Pos.Z-soldier.Station.Z)>soldier.MaxStepHeight)
                for(int i=6;i<port.Guns.Size();i++)if(port.Guns[i]==soldier.Gun){soldier.BeginCrewRoute(i-6);break;}
            victim=port.Victory?null:CaelumSiegeWork.Guard(soldier);post=soldier.CrewPost();
            if(playerCrew)post=CaelumMachineOwnership.Post(soldier);
            else if(military!=null && soldier.MilitaryOrderKind!=CaelumMilitaryData.NONE && soldier.Gun==null)post=military.Post(soldier);
            hasPost=playerCrew || soldier.Gun!=null || victim==null
                || (military!=null && soldier.MilitaryOrderKind!=CaelumMilitaryData.NONE)
                || (victim.Pos-post).Length()>CaelumPortData.COMMAND_LINK_RADIUS;
            if(soldier.NavigationTarget==null)soldier.NavigationTarget=Actor.Spawn("CaelumSewerEscapeTarget",post);
            goal=soldier.NavigationTarget;
        }
        else
        {
            victim=port.AttackerTarget(entry);
            if(entry.CrewMachine!=null && !entry.CrewMachine.Neutralized)
            {hasPost=true;post=entry.CrewPost();}
            if(CaelumBarracasData.IsCurrent() && hasPost && entry.CrewMachine is 'CaelumCannon' && CaelumBarracasMarch.Pending(entry))
                post=CaelumBarracasMarch.Destination(entry);
            if(entry.NavigationTarget==null)entry.NavigationTarget=Actor.Spawn("CaelumSewerEscapeTarget",body.Pos);
            goal=entry.NavigationTarget;
        }
        // Un operador conserva su puesto; el resto busca dentro del sector de defensa ya autorizado.
        if(soldier!=null && !playerCrew && soldier.Gun==null && victim==null && (military==null || soldier.MilitaryOrderKind==CaelumMilitaryData.NONE))
        {
            let search=CaelumVisualPerception.SearchGoal(body);
            if(search!=null && (search.Pos-post).Length()<=CaelumPortData.COMMAND_LINK_RADIUS)
            {CaelumVisualPerception.SearchPulse(body);return true;}
        }
        if(victim is "CaelumSearchPoint")
        {
            let ram=hasPost?CrewRam(body):null;
            // La memoria persiste, pero no sustituye el puesto de la dotacion
            // movil. Un enemigo visible sigue las reglas normales de combate.
            bool frontMarch=CaelumBarracasData.IsCurrent() && entry!=null && CaelumBarracasMarch.Pending(entry);
            // La orden de alcanzar el frente conserva su destino ante un ruido;
            // la evidencia sigue guardada y los enemigos visibles no se omiten.
            if((ram!=null && ram.CrewLayoutRevision>0) || frontMarch
                || (CaelumBarracasData.IsCurrent() && entry!=null && hasPost && entry.CrewMachine is 'CaelumCannon'))victim=null;
            else {CaelumVisualPerception.SearchPulse(body);return true;}
        }
        bool nearEnemy=victim!=null && victim.health>0 && body.Distance2D(victim)<=body.MeleeRange+victim.Radius;
        if(soldier!=null && soldier.Carbine!=null)soldier.Carbine.Select(!nearEnemy);
        let postRam=hasPost?CrewRam(body):null;
        double postReach=postRam!=null && postRam.CrewLayoutRevision>0?postRam.CrewPostReach():body.Radius;
        if(hasPost && !nearEnemy && (body.Pos-post).Length()>postReach)
        {
            if(soldier!=null && !playerCrew && military!=null && soldier.MilitaryOrderKind!=CaelumMilitaryData.NONE && soldier.Gun==null)
            {
                if(!body.InStateSequence(body.CurState,body.SeeState)){body.SetState(body.SeeState);return true;}
                soldier.MilitaryMoving=true;soldier.MilitaryCrewStep=-1;
            }
            WalkTo(body,goal,post);
            if(soldier!=null && soldier.MilitaryMoving && military!=null
                && !military.Formation.SingleFile && (body.BlockingLine!=null || body.BlockingMobj!=null))
            {military.Formation.SingleFile=true;military.Formation.LayoutDirty=true;military.Formation.RecoveryProbeReady=false;}
            if(soldier!=null)soldier.MilitaryMoving=false;
            return true;
        }
        if(soldier==null && victim==null && !hasPost)
        {
            // La puerta es un destino de marcha conocido. El defensor mas
            // cercano, aun oculto, nunca puede sustituirlo como coordenada viva.
            vector3 gate=LaneGate(entry.Lane);
            if(CaelumBarracasData.IsCurrent() && CaelumBarracasMarch.Pending(entry))gate=CaelumBarracasMarch.Destination(entry);
            let formation=body.Formation!=null ? body.Formation.Group : null;
            if(formation!=null)
            {
                formation.Refresh();
                if(formation.Leader!=null && formation.Leader.Body==body)
                    formation.Heading=VectorAngle(gate.X-body.Pos.X,gate.Y-body.Pos.Y);
                else if(formation.Follow(body.Formation))return true;
            }
            if((body.Pos.XY-gate.XY).Length()>body.Radius)WalkTo(body,goal,gate);
            else {body.target=null;body.Vel.X=0;body.Vel.Y=0;}
            return true;
        }
        if(victim==null || victim.health<=0){body.target=null;return true;}
        if(!hasPost && !nearEnemy && body.Formation!=null
            && (soldier==null || military==null || soldier.MilitaryOrderKind!=CaelumMilitaryData.NONE)
            && body.Formation.Group.RegroupCombat(body.Formation,victim))return true;
        body.target=victim;
        if(soldier!=null && soldier.Carbine!=null && !nearEnemy && soldier.Carbine.Attack(soldier,victim))return true;
        bool canCast=soldier==null;
        if(!body.InStateSequence(body.CurState,body.SeeState))body.SetState(body.SeeState);
        else if(hasPost && !nearEnemy)
        {
            if(soldier!=null)body.ThermalChase(null,null,CHF_DONTMOVE|CHF_DONTLOOKALLAROUND);
            else if(canCast)body.ThermalChase(null,"Missile",CHF_DONTMOVE|CHF_DONTLOOKALLAROUND);
            else body.ThermalChase(null,null,CHF_DONTMOVE|CHF_DONTLOOKALLAROUND);
        }
        else
        {
            if(canCast)body.ThermalChase("Melee","Missile");
            else body.ThermalChase("Melee",null);
        }
        return true;
    }

    void Withdraw(CaelumSiegeCombatant entry)
    {
        let body=entry.Body;let exitNode=entry.ExitNode;
        if(body==null || exitNode==null)return;
        if((body.Pos.XY-exitNode.Pos.XY).Length()<=exitNode.Radius
            && Abs(body.Pos.Z-exitNode.Pos.Z)<=body.MaxStepHeight && body.CheckSight(exitNode))
        {entry.Exited=true;if(entry.NavigationTarget!=null)entry.NavigationTarget.Destroy();body.Destroy();return;}
        vector3 destination=exitNode.Pos;
        if(CaelumBarracasData.IsCurrent())
        {
            destination=CaelumBarracasRetreat.Destination(entry);
            // El cierre automatico puede ocurrir despues de abrir por victoria.
            // Pedir el paso al llegar conserva Used, sus permisos y su temporizador.
            if(Victory)for(int i=0;i<Gates.Size();i++)
            {
                let gate=Gates[i];
                if(gate!=null && !gate.Broken && !gate.Opened
                    && body.Distance2D(gate)<=CaelumPortData.ROUTE_RADIUS)gate.Used(body);
            }
        }
        else if((body.Pos.Y-CaelumPortData.GateY())*CaelumPortData.OutsideSign()<CaelumPortData.ROUTE_RADIUS)
            destination=(CaelumPortData.GateX(entry.Lane),CaelumPortData.GateY()+CaelumPortData.OutsideSign()*CaelumPortData.ROUTE_RADIUS*2,0);
        if(entry.NavigationTarget==null)entry.NavigationTarget=Spawn("CaelumSewerEscapeTarget",destination);
        body.Vel.X=0;body.Vel.Y=0;
        if(level.time%4==entry.StableIdentity%4)WalkTo(body,entry.NavigationTarget,destination);
    }

    void Calendar(CaelumPlayer user,double actualCivil=-1)
    {
        CaelumBattleConsequences.Calendar(user);
        let agenda=CaelumScheduleState.Get(user,true);if(agenda==null)return;
        bool lost=Director!=null && Director.Defeated && !Victory;
        bool revised=CaelumChapter.Read(user)!=null;
        String attackTitle=revised?"CA_CH_17_0":"CA_PORT_OBJECTIVES";
        if(CaelumCityData.Enabled() && !Victory && !lost)
        {
            let scheduled=agenda.Add("port16_siege_start",CaelumScheduleRules.SIEGE,attackTitle,"MAP03",
                CaelumCityWorld.SiegeDay(),CaelumCityData.SIEGE_HOUR*CaelumWorldClock.TicsPerHour(),0,1,"port16_siege");
            if(scheduled!=null)scheduled.Value=1;
            CaelumScheduleState.Sync(user);return;
        }
        String key=lost?"port447_siege_defeat":Victory ? "port16_siege_end" : "port16_siege_start";
        String title=lost?"CA_BATTLE_DEFEAT":Victory ? (revised?"CA_CH_18_0":"CA_PORT_AFTER") : attackTitle;
        if(lost && actualCivil<0)actualCivil=Director.DefeatCivil;
        if(agenda.FindKey(key)!=null)return;
        CaelumScheduledEvent e;
        if(actualCivil<0)e=agenda.AddAfter(user,key,CaelumScheduleRules.SIEGE,title,"MAP03",0,0,1,"port16_siege");
        else
        {
            int day=int(Floor(actualCivil/86400));
            int tic=int((actualCivil-double(day)*86400)*CaelumWorldClock.TicsPerHour()/3600);
            e=agenda.Add(key,CaelumScheduleRules.SIEGE,title,"MAP03",day,tic,0,1,"port16_siege",false);
        }
        if(e!=null)e.Value=Victory || lost ? 0 : 1;
        CaelumScheduleState.Sync(user);
    }

    void ProcessNavigationQueue()
    {
        // Ambas colas comparten una sola busqueda local por tic; alternar evita
        // que los defensores o los recien llegados monopolicen ese presupuesto.
        if(FrontPathQueue.Size()>0 && (CityPathQueue.Size()==0 || FrontPathTurn))
        {
            let entry=FrontPathQueue[0];FrontPathQueue.Delete(0);FrontPathTurn=false;
            if(entry!=null && entry.FrontNavigation!=null)
            {
                entry.FrontNavigation.Queued=false;
                if(entry.Body!=null && entry.Body.health>0 && !entry.Exited && !entry.ConfirmedDead)
                    entry.FrontNavigation.BuildFor(entry.Body);
            }
            return;
        }
        if(CityPathQueue.Size()>0)
        {
            FrontPathTurn=true;
            let waiting=CityPathQueue[0];CityPathQueue.Delete(0);
            if(waiting!=null && waiting.CityNavigation!=null)
            {
                waiting.CityNavigation.Queued=false;
                if(waiting.health>0 && (!waiting.DeploymentComplete || waiting.ReturningFromYield || waiting.FollowingCrewRoute
                    || (CaelumMilitaryGroup.Find(waiting)!=null && waiting.MilitaryOrderKind!=CaelumMilitaryData.NONE)))waiting.CityNavigation.Build(waiting);
            }
        }
    }

    override void Tick()
    {
        EnsureSubcaptain();
        EnsureMilitary();
        if(Military!=null && level.time%CaelumPortData.COMMAND_UPDATE_TICS==0)Military.Tick();
        if(RentalAgentRevision<CaelumPortQuestData.REVISION && SetupRevision>0 && CaelumHouseHub.IsCity(self))
        {
            RentalAgent=CaelumRentalAgent(Spawn("CaelumRentalAgent",CaelumPortQuestData.AgentPosition(),NO_REPLACE));
            if(RentalAgent!=null)RentalAgentRevision=CaelumPortQuestData.REVISION;
        }
        CaelumCityInteriorDoors.Ensure(self);
        ProcessNavigationQueue();
        if(SetupRevision==0)
        {
            if(CaelumCityWorld.Prepare())
            {
                Deploy();
                if(UnvisitedCalendarPending)CaelumAbsentBattles.FirstArrival(self);
            }
            return;
        }
        if(CaelumCityData.Enabled() && !SiegeStarted)
        {
            EnsureDirector();
            for(int i=0;i<MAXPLAYERS;i++)if(playeringame[i] && players[i].mo!=null)Calendar(CaelumPlayer(players[i].mo));
            RefreshDensity();
            if(CaelumCityWorld.SiegeDue())Deploy(true);
            return;
        }
        EnsureReinforcements();
        if(FormationRevision<CaelumFormationData.REVISION)CommandDirty=true;
        RefreshDensity();
        if(!RosterSealed && !ActivateDeployment())return;
        Super.Tick();
        ObserveBattle();
        Reinforcements.Tick(self);
        if(Victory && !Aftermath)
        {
            Aftermath=true;
            for(int i=0;i<Guns.Size();i++){Guns[i].CancelShot();if(Guns[i].Defending)Guns[i].Armed=false;}
            for(int i=0;i<Gates.Size();i++)if(!Gates[i].Broken){Gates[i].Opened=true;Gates[i].RefreshPassage();}
        }
        if(!Victory)
        {
            if(CommandDirty || level.time%CaelumPortData.COMMAND_UPDATE_TICS==0)
            {
                RefillCrews();ElectCommands();
                // En alta densidad las consultas individuales y de grupo eligen su propio blanco.
                if(!HighDensity)RefreshTargets();
                if(CaelumBarracasData.IsCurrent())CaelumBarracasAssault.UpdateReserves(self);
            }
            OrderGuns();
        }
        for(int i=0;i<MAXPLAYERS;i++)if(playeringame[i] && players[i].mo!=null)Calendar(CaelumPlayer(players[i].mo));
    }

    bool ActivateDeployment(bool summarized=false)
    {
        if(RosterSealed)return true;
        if(!summarized && level.time<=SetupTick)return false;
        SealRoster();
        if(CaelumBarracasData.IsCurrent())CaelumBarracasAssault.UpdateReserves(self);
        else for(int i=0;i<Machines.Size();i++)if(Machines[i] is "CaelumBatteringRam")CaelumBatteringRam(Machines[i]).ActivateRam();
        for(int i=0;i<Guns.Size();i++)if(CaelumPortData.ActiveGun(i))Guns[i].ActivateCannon(0);
        CommandDirty=true;
        let zone=Spawn("CaelumTimeAdvanceZone",CaelumPortData.BedPosition());
        return true;
    }
}

// El punto final no viaja a los mapas de diagnóstico ni entrega otra carta.
class CaelumPortCompletion : Actor
{
    bool Complete;
    override bool Used(Actor activator)
    {
        let user=CaelumPlayer(activator);let port=CaelumPortSiege.Get();
        if(user==null || !CaelumUseGeometry.AimedAt(user,self))return false;
        let record=user.GetPersistentCharacterState(false);
        let chapter=CaelumChapter.Read(user);
        if(chapter!=null)
        {
            if(port!=null && port.Victory && !chapter.Completed)
            {
                chapter.Returned=false;
                chapter.Change(user,CaelumChapterData.VICTORY);
            }
            else CaelumNotifications.Notify(user,StringTable.Localize(chapter.Completed?"CA_CH_21_0":"CA_CH_17_0",false));
            return true;
        }
        bool ready=port!=null && port.Victory && record!=null && record.HasTarotCard(CaelumConstants.TAROT_WANDS_KNIGHT);
        CaelumNotifications.Notify(user,StringTable.Localize(ready ? "CA_PORT_END" : "CA_PORT_OBJECTIVES",false));
        if(ready && !Complete){Complete=true;S_ChangeMusic("CA_MUS01");}
        return true;
    }
    Default { Radius 20;Height 128;+SOLID +NOGRAVITY +WALLSPRITE Tag "$CA_PORT_END_SIGN"; }
    States { Spawn: CSGT A -1;Stop; }
}
