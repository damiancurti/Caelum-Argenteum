// Los hitos pertenecen al hub nativo. Sólo se consultan sus TID al usar un
// puesto. Las capturas y el consentimiento siguen siendo del jugador.
class CaelumAtlasSite : Actor
{
    enum SiteKind { FIRST, SECOND, THIRD, FOURTH, SIDE_A, SIDE_B, DISCOVERY, PUZZLE, ENCOUNTER, INHABITANT }
    int Seen, DistrictClues, DistrictSolved;
    bool Resolved, EncounterStarted, RevisitOpened;
    int PlantingRevision, WildlifeRevision;
    Actor Opponent;

    static CaelumAtlasSite Journal()
    {
        return CaelumAtlasSite(ActorIterator.Create(32000,"CaelumAtlasSite").Next());
    }

    static clearscope String Brief(int sheet)
    {
        return StringTable.Localize("CA_ATLAS_SOURCE_LANG",false)=="es"?
            CaelumAtlasLayoutData.BriefSpanish(sheet):CaelumAtlasLayoutData.BriefEnglish(sheet);
    }
    static void Say(CaelumPlayer user, String key)
    {
        CaelumNotifications.Notify(user,StringTable.Localize(key,false));
    }

    override void PostBeginPlay()
    {
        Super.PostBeginPlay();
        String title=CaelumAtlasLayoutData.Note(args[0],args[2]);
        if(title!="")SetTag(title);
        if(GetClassName()=='CaelumAtlasSite' || GetClassName()=='CaelumAtlasEncounter')frame=args[1];
    }

    void Offer(CaelumPlayer user)
    {
        int card=CaelumAtlasData.Card(args[0]);
        if(!CaelumArcanaSources.AdditionalCard(card))return;
        let record=user.GetPersistentCharacterState(false);
        if(record==null || record.HasTarotCard(card))return;
        if(card==CaelumEssenceAcquisitionData.FINAL_CARD &&
           record.CountTarotCards()!=CaelumEssenceAcquisitionData.FINAL_PREREQUISITE_COUNT)
        {Say(user,"CA_ATLAS_WORLD");return;}
        // El sitio permanece accesible para los demás miembros que completen la captura.
        vector2 face=(Cos(user.Angle),Sin(user.Angle));
        CaelumArcanaSources.PlaceReward(user,card,(user.Pos.X+face.X*32,user.Pos.Y+face.Y*32,user.FloorZ));
    }

    void StartEncounter(CaelumAtlasSite journal, CaelumPlayer user)
    {
        if(journal.EncounterStarted || args[3]!=0)return;
        String cls=CaelumAtlasLayoutData.Opponent(args[0]);
        if(cls=="")return;
        class<Actor> enemy=cls;
        if(enemy==null)return;
        double facing=AngleTo(user);
        let body=Spawn(enemy,(Pos.X-Cos(facing)*(GetDefaultByType(enemy).Radius+Radius+8),
            Pos.Y-Sin(facing)*(GetDefaultByType(enemy).Radius+Radius+8),FloorZ),NO_REPLACE);
        if(body==null)return;
        body.SetOrigin((body.Pos.X,body.Pos.Y,body.FloorZ),false);
        journal.Opponent=body;journal.EncounterStarted=true;
    }

    String Emblem(int index)
    {
        static const String keys[]={
            "CA_ATLAS_CIRCLE","CA_ATLAS_DIAMOND","CA_ATLAS_CROSS",
            "CA_ATLAS_WEIGHT_SMALL","CA_ATLAS_WEIGHT_MEDIUM","CA_ATLAS_WEIGHT_LARGE",
            "CA_ATLAS_WATER_LOW","CA_ATLAS_WATER_MEDIUM","CA_ATLAS_WATER_HIGH",
            "CA_ATLAS_RAIL_LEFT","CA_ATLAS_RAIL_STRAIGHT","CA_ATLAS_RAIL_RIGHT"
        };
        return StringTable.Localize(keys[3*CaelumAtlasLayoutData.Indicator(args[0],args[3])+index],false);
    }

    void ReadMarks(CaelumPlayer user)
    {
        int seal=args[4];
        int second=(seal+(args[1]==SECOND?1:2))%3;
        int left=Min(seal,second),right=Max(seal,second);
        CaelumNotifications.Notify(user,String.Format(StringTable.Localize("CA_ATLAS_IMPRINTS",false),Emblem(left),Emblem(right)));
    }

    bool Resolve(CaelumAtlasSite journal,CaelumPlayer user)
    {
        int sheet=args[0];
        if(sheet==3 || sheet==79 || sheet==80)return false;
        if(journal.Resolved)return true;
        if((journal.Seen&(1<<SECOND))==0 || (journal.Seen&(1<<THIRD))==0)
        {Say(user,"CA_ATLAS_EVIDENCE");return false;}
        if((sheet==4 || sheet==48 || sheet==50 || sheet==64) && (journal.Seen&(1<<FIRST))==0)
        {Say(user,"CA_ATLAS_FIRST");return false;}
        if(sheet==8 || sheet==12 || sheet==17 || sheet==21 || sheet==51)
        {
            if(!journal.EncounterStarted || (journal.Opponent!=null && journal.Opponent.health>0))
            {Say(user,"CA_ATLAS_ENCOUNTER");return false;}
        }
        // El fallo del tribunal depende de las dos galerías de testimonios.
        if(sheet==52 && (journal.Seen&((1<<SIDE_A)|(1<<SIDE_B)))!=((1<<SIDE_A)|(1<<SIDE_B)))
        {Say(user,"CA_ATLAS_TRIBUNAL");return false;}
        journal.Resolved=true;
        if(sheet==78)
        {
            for(int slot=0;slot<MAXPLAYERS;slot++)if(playeringame[slot])
            {
                let rec=CaelumChartRoute.Record(CaelumPlayer(players[slot].mo));
                if(rec!=null && rec.ChartVisits[77])rec.ChartPass=true;
            }
        }
        CaelumAtlasApparatus.ActivateAt(0);
        Floor_LowerToLowest(9370,8);
        Say(user,sheet==52?"CA_ATLAS_BANISH":"CA_ATLAS_RESOLVED");
        return true;
    }

    override bool Used(Actor activator)
    {
        let user=CaelumPlayer(activator);
        if(!CaelumPlayerAuthority.CanMutate(user) || !CaelumUseGeometry.AimedAt(user,self))return false;
        let journal=Journal();if(journal==null)return false;
        if(self is "CaelumAtlasWitness")CaelumSocialWorld.Greet(user,self);
        int sheet=args[0],kind=args[1];
        CaelumPoiKnowledge.Record(user,String.Format("atlas-%d-%d",sheet,args[2]),
            CaelumPoiData.ROOM,"CA_ATLAS_LANDMARK",Pos);
        bool original=StringTable.Localize("CA_ATLAS_SOURCE_LANG",false)=="es";
        String note=CaelumAtlasLayoutData.Note(sheet,args[2]);
        if(kind==FIRST || (kind>=SIDE_A && !original))note=Brief(sheet);
        CaelumNotifications.Notify(user,note);
        if(args[3]!=0)
        {
            int bit=1<<(args[3]-(sheet==4?5:10));
            if(kind==DISCOVERY){journal.DistrictClues|=bit;
                CaelumNotifications.Notify(user,String.Format(StringTable.Localize("CA_ATLAS_DISTRICT_MARK",false),Emblem((args[4]+args[3])%3)));}
            if(kind==PUZZLE)
            {
                if((journal.DistrictClues&bit)==0){Say(user,"CA_ATLAS_DISTRICT_CLUE");return true;}
                Say(user,"CA_ATLAS_SELECT");
            }
            if(kind==INHABITANT)Say(user,"CA_ATLAS_DISTRICT_CLUE");
            return true;
        }
        journal.Seen|=1<<kind;
        if(kind>=FIRST && kind<FOURTH)
        {
            let next=CaelumAtlasSite(ActorIterator.Create(32001+kind,"CaelumAtlasSite").Next());
            if(next!=null)CaelumNotifications.Notify(user,String.Format(StringTable.Localize("CA_ATLAS_BEARING",false),
                next.GetTag(""),int(Distance2D(next)/32),int(AngleTo(next))));
        }
        if(kind==ENCOUNTER)StartEncounter(journal,user);
        if(sheet==80 && (kind==THIRD || kind==ENCOUNTER || kind==PUZZLE))
        {
            Say(user,CaelumCampaignEligibility.EligibleParticipantMask()!=0?"CA_ATLAS_AUDIENCE":"CA_ATLAS_SELENE");
            return true;
        }
        if(sheet==79 && (kind==THIRD || kind==PUZZLE)){Offer(user);return true;}
        if((kind==SECOND || kind==THIRD) && sheet>=4 && sheet<78)ReadMarks(user);
        if(kind==PUZZLE)
        {
            if(sheet==78){Resolve(journal,user);return true;}
            if(journal.Resolved)Offer(user);
            else if(sheet>=4 && sheet<78)Say(user,"CA_ATLAS_SELECT");
        }
        if(kind==FIRST || kind==INHABITANT)
        {
            if(journal.Resolved)Offer(user);
            else Say(user,"CA_ATLAS_EVIDENCE");
        }
        return true;
    }

    Default { Radius 12; Height 78; +SOLID +CANNOTPUSH +DONTTHRUST +INVULNERABLE Scale 0.6; }
    States { Spawn: ATWM A -1; Stop; }
}

class CaelumAtlasRevisit : CaelumAtlasSite
{
    override void PostBeginPlay(){Super.PostBeginPlay();SetTag(CaelumTarotArt.DisplayName(args[1]));}
    override bool Used(Actor activator)
    {
        let user=CaelumPlayer(activator);let j=Journal();
        if(j==null || !CaelumPlayerAuthority.CanMutate(user) || !CaelumUseGeometry.AimedAt(user,self))return false;
        if(!j.RevisitOpened && !CaelumTarotService.IsActive(user.GetPersistentCharacterState(false),args[1]))
        {
            CaelumNotifications.Notify(user,String.Format(StringTable.Localize("CA_ATLAS_REVISIT",false),CaelumTarotArt.DisplayName(args[1])));return true;
        }
        j.RevisitOpened=true;Floor_LowerToLowest(9378,8);Say(user,"CA_ATLAS_RESOLVED");return true;
    }
    States { Spawn: ATWM G -1; Stop; }
}

class CaelumAtlasEncounter : CaelumAtlasSite
{
    bool Finished;
    override void Tick()
    {
        Super.Tick();
        if(Finished || level.time % TICRATE!=0)return;
        if(CaelumAtlasLayoutData.Opponent(args[0])==""){Finished=true;return;}
        let j=Journal();
        if(j==null)return;
        if(j.EncounterStarted){Finished=true;return;}
        // Un único emplazamiento marcado, una consulta al padrón por segundo.
        // El enemigo entra en su propia IA al acercarse por el recorrido lateral.
        for(int i=0;i<MAXPLAYERS;i++)
        {
            if(!playeringame[i])continue;
            let user=CaelumPlayer(players[i].mo);
            if(user==null || user.health<=0 || Distance2D(user)>user.UseRange*4 || !CheckSight(user))continue;
            StartEncounter(j,user);Finished=j.EncounterStarted;return;
        }
    }
}

class CaelumAtlasSeal : CaelumAtlasSite
{
    override void PostBeginPlay()
    {
        Super.PostBeginPlay();
        static const String sprites[]={"ATWM","ATWG","ATWL","ATRL"};
        int theme=CaelumAtlasLayoutData.Indicator(args[0],args[3]);
        sprite=GetSpriteIndex(sprites[theme]);frame=(theme==0?15:0)+args[1];
        SetTag(Emblem(args[1]));
    }
    override bool Used(Actor activator)
    {
        let user=CaelumPlayer(activator);let journal=Journal();
        if(!CaelumPlayerAuthority.CanMutate(user) || journal==null || !CaelumUseGeometry.AimedAt(user,self))return false;
        if(args[3]!=0)
        {
            int district=args[3]-(args[0]==4?5:10),bit=1<<district;
            if((journal.DistrictClues&bit)==0){Say(user,"CA_ATLAS_DISTRICT_CLUE");return true;}
            if(args[1]!=(args[4]+args[3])%3){Say(user,"CA_ATLAS_MISMATCH");return true;}
            journal.DistrictSolved|=bit;CaelumAtlasApparatus.ActivateAt(args[3]);Floor_LowerToLowest(9371+district,8);Say(user,"CA_ATLAS_RESOLVED");return true;
        }
        if(args[1]!=args[4]){Say(user,"CA_ATLAS_MISMATCH");return true;}
        if(Resolve(journal,user))Offer(user);
        return true;
    }
    Default { Scale 0.70; }
    States { Spawn: ATWM P -1; Stop; }
}

class CaelumAtlasWitness : CaelumAtlasSite
{
    CaelumTownFigure TownFigure;
    override void Tick()
    {
        Super.Tick();
        if(TownFigure==null && !bDestroyed)TownFigure=CaelumTownFigure.Attach(self,CaelumTownWardrobe.WITNESS,(args[0]<<8)+args[2]);
    }

    Default { Scale 0.45; }
    States { Spawn: DOID A -1; Stop; }
}

class CaelumAtlasPassage : CaelumAtlasSite
{
    static clearscope String MapFor(int index)
    {
        if(index==3)return "CABARRAS";
        if(index==4)return "CABAPLAN";
        if(index==83)return "MAP03";
        if(index==84)return "CABAIRES";
        return CaelumAtlasData.Destination(index);
    }
    clearscope String TargetName() const
    {
        if(args[1]==83 || args[1]==84)return args[1]==83?"Barracas al Sud":"Buenos Aires";
        return CaelumAtlasLayoutData.Title(args[1]);
    }
    override void PostBeginPlay(){Super.PostBeginPlay();SetTag(TargetName());}
    bool Available(CaelumPlayer user)
    {
        if(user==null || !CaelumUseGeometry.AimedAt(user,self) || !user.CheckSight(self))return false;
        let record=user.GetPersistentCharacterState(false);
        let journey=CaelumJourneyState.Get(user);
        if(record==null || !record.ProfileCommitted || record.WorldPendingConnection!=0
            || (journey!=null && journey.Status==CaelumJourneyState.STATUS_DEPARTED) || user.CombatChannelModeActive)return false;
        if(!CaelumBattleConsequences.AllowDeparture(user))return false;
        if(level.MapName=="CABARRAS" && args[1]!=83 && CaelumBattleConsequences.Closed(user))
        {Say(user,"CA_CITY_SERVICES_CLOSED");return false;}
        if(args[0]==78 && args[1]==79)
        {
            let board=Journal();if(board==null || !board.Resolved){Say(user,"CA_ATLAS_BOARD");return false;}
        }
        return level.MapName==MapFor(args[0]) && LevelInfo.MapExists(MapFor(args[1]));
    }
    override bool Used(Actor activator)
    {
        let user=CaelumPlayer(activator);if(!Available(user))return false;
        let vote=CaelumCooperativeTravel.Draft(user,false,true);if(vote==null)return false;
        vote.Kind=CaelumCooperativeTravel.ATLAS;vote.AtlasPortal=self;
        vote.Destination=MapFor(args[1]);vote.Entry=args[2];
        if(!vote.Publish())return false;
        return multiplayer || vote.Request(user,CaelumCooperativeTravel.ACCEPT,vote.Serial);
    }
    Default { Scale 0.82; }
    States { Spawn: ATWM O -1; Stop; }
}

class CaelumAtlasHubEvents : EventHandler
{
    override void WorldLoaded(WorldEvent e)
    {
        int core=level.MapName=="MAP03"?83:level.MapName=="CABAIRES"?84:0;
        if(core==0 || ActorIterator.Create(32510,"CaelumAtlasPassage").Next()!=null)return;
        let marker=CaelumAtlasPassage(Actor.Spawn("CaelumAtlasPassage",CaelumAtlasHubData.CoreExit(core),NO_REPLACE));
        if(marker==null)return;
        marker.args[0]=core;marker.args[1]=core-80;marker.args[2]=1;
        marker.SetOrigin((marker.Pos.X,marker.Pos.Y,marker.FloorZ),false);
        marker.SetTag(marker.TargetName());marker.ChangeTID(32510);
    }
}

// También se activa al restaurar una partida de una versión anterior.
class CaelumAtlasHabitatEvents : StaticEventHandler
{
    // Conserva el TEXTMAP de los guardados. Al cargar se consulta sólo el punto
    // del marcador histórico, nunca las camas que haya instalado el jugador.
    static void RetireOutdoorCot(int sheet)
    {
        int id=CaelumAtlasLayoutData.RetiredCotWitness(sheet);
        if(id==0)return;
        let witness=ActorIterator.Create(id,"CaelumAtlasWitness").Next();
        if(witness==null)return;
        vector3 point=witness.Pos-(128,96,0);
        let shape=GetDefaultByType("CaelumRestBed");
        let nearby=BlockThingsIterator.CreateFromPos(point.X,point.Y,point.Z,shape.Height,shape.Radius,false);
        while(nearby.Next())
        {
            let bed=CaelumRestBed(nearby.thing);
            if(bed==null || bed.GetClassName()!='CaelumRestBed' || bed.PackedItem!=null
                || bed.TrialSlot!=0 || bed.Pos.XY!=point.XY)continue;
            bed.RetireWhenFree=true;
            if(bed.Occupant==null)bed.Destroy();
            return;
        }
    }

    override void WorldLoaded(WorldEvent e)
    {
        // Un guardado anterior puede mantener al jugador quieto sobre un sector
        // incorrecto del atlas. Reenlazarlo conserva su posición e inventario.
        if ((e.IsSaveGame || e.IsReopen) && CaelumAtlasLayoutData.HasSpatialNodes(level.MapName))
        {
            for (int i = 0; i < MAXPLAYERS; i++)
            {
                if (!playeringame[i]) continue;
                let body = players[i].mo;
                if (body == null || body.CurSector == level.PointInSector(body.Pos.XY)) continue;
                body.SetOrigin(body.Pos, false);
                body.FindFloorCeiling();
                body.UpdateWaterLevel(false);
            }
        }
        let site=CaelumAtlasSite.Journal();
        if(site!=null)RetireOutdoorCot(site.args[0]);
        CaelumDomesticAnimalRoster.Install();
        if(site!=null && site.PlantingRevision<1)
        {
            CaelumAtlasPlantings.Install(site.args[0]);
            site.PlantingRevision=1;
        }
        if(site!=null && site.WildlifeRevision<1)
        {
            CaelumWildlifePlacement.Install(site.args[0]);
            site.WildlifeRevision=1;
        }
        if(site!=null && site.WildlifeRevision<2)
        {
            CaelumNativeWildlifePlacement.Install(site.args[0]);
            site.WildlifeRevision=2;
        }
    }
}
