// #1170. Sólo se entrega al crear un personaje nuevo. La ausencia del
// inventario mantiene intactos los objetivos y las escenas de partidas previas.
class CaelumChapter : Inventory
{
    int Revision, Step, Page, Correct, Seen, SwordId;
    int GuestHouse, HintUntil;
    bool BossFallen, InRuins, Welcomed, SawBattle, Completed;
    bool MinotaurKilled, Returned;
    bool FreezeOwned, GuardIntroduced;

    static clearscope CaelumChapter Read(Actor user)
    {
        return user==null?null:CaelumChapter(user.FindInventory("CaelumChapter"));
    }

    static void Start(CaelumPlayer user)
    {
        if(level.MapName!="MAP01" || multiplayer || Read(user)!=null || !user.CharacterCreationComplete)return;
        let chapter=CaelumChapter(Actor.Spawn("CaelumChapter",user.Pos,NO_REPLACE));
        if(chapter==null)return;
        chapter.AttachToOwner(user);
        chapter.Revision=CaelumChapterData.REVISION;
        chapter.Step=CaelumChapterData.OFFER;
        chapter.GuestHouse=CaelumPropertyData.CENTRAL_HOUSE;
    }

    static CaelumChapter Active()
    {
        if(multiplayer || !playeringame[0])return null;
        return Read(players[0].mo);
    }

    clearscope bool Dialog()
    {
        return Step==CaelumChapterData.OFFER || Step==CaelumChapterData.QUIZ
            || Step==CaelumChapterData.WARNING || Step==CaelumChapterData.MEETING
            || Step==CaelumChapterData.FALL || Step==CaelumChapterData.WAKE
            || Step==CaelumChapterData.SEWER || Step==CaelumChapterData.SHELTER
            || Step==CaelumChapterData.EPILOGUE || Step==CaelumChapterData.VICTORY
            || (Step==CaelumChapterData.GUIDES && Page!=0);
    }

    void Change(CaelumPlayer user,int nextStep,int nextPage=0)
    {
        Step=nextStep;Page=nextPage;
        HintUntil=level.time+CaelumNotifications.Duration(user);
        if(FreezeOwned && !Dialog()){user.player.cheats&=~CF_TOTALLYFROZEN;FreezeOwned=false;}
        if(Dialog() && !(user.player.cheats&CF_TOTALLYFROZEN))
        {
            user.player.cheats|=CF_TOTALLYFROZEN;
            FreezeOwned=true;
        }
    }

    // Se mantiene la identidad de la espada al cambiar de perspectiva.
    void EquipSword(CaelumPlayer user)
    {
        if(SwordId>0 || user.WeaponModel==null)return;
        int type=CaelumConstants.WEAPON_TYPE_SWORD;
        int size=CaelumEquipmentRules.ResolveAcquisitionSize(user,CaelumEquipmentRules.CHARACTER_DEFAULT,user.WeaponModel.Size);
        let item=CaelumEquipmentItem(Actor.Spawn("CaelumWeaponPickup",user.Pos,NO_REPLACE));
        if(item==null)return;
        item.EquipmentKind=CaelumConstants.EQUIPMENT_KIND_WEAPON;
        item.ItemType=type;item.Tier=1;item.ArmorSlot=-1;
        item.EquipmentSize=size;item.SizePolicy=CaelumEquipmentRules.CHARACTER_DEFAULT;
        item.EssenceType=CaelumConstants.ESSENCE_FIRE;
        item.UnitWeight=user.WeaponModel.GetWeightFor(type,1,size);
        item.Durability=user.WeaponModel.GetMaximumDurabilityFor(type,1,size);
        item.WeaponDurabilityRevision=CaelumAttackRules.DURABILITY_REVISION;
        item.PickupDataInitialized=true;item.AcquisitionResolved=true;
        item.AttachToOwner(user);user.EnsureEquipmentItemId(item);
        SwordId=item.ItemId;
        item.Equipped=true;
        user.ActivateExactEquippedWeapon(item);user.EnsureWeaponFamilySelectors();
        user.OnNativeInventoryChanged();user.PersistCharacterState();
    }

    static void Move(CaelumPlayer user,vector3 spot,double facing)
    {
        user.Vel=(0,0,0);user.SetOrigin(spot,false);
        user.Angle=facing;user.Pitch=0;user.ClearInterpolation();
    }

    void TravelTo(CaelumPlayer user,String destination)
    {
        if(FreezeOwned){user.player.cheats&=~CF_TOTALLYFROZEN;FreezeOwned=false;}
        user.PersistCharacterState();
        CaelumDeadTraveler.ChangeMap(destination,0,CHANGELEVEL_NOINTERMISSION);
    }

    void Answer(CaelumPlayer user,int expectedStep,int expectedPage,int choice)
    {
        if(Owner!=user || Step!=expectedStep || Page!=expectedPage || user.health<=0
            || user.player==null || !user.CharacterCreationComplete || user.CreationWizardOpen
            || user.HasActiveConversation() || multiplayer)return;
        let scene=CaelumMainM00QuestController(EventHandler.Find("CaelumMainM00QuestController"));
        if(scene==null)return;
        switch(Step)
        {
        case CaelumChapterData.OFFER:
            if(level.MapName!="CAPRE")return;
            Correct=0;
            Change(user,choice==1?CaelumChapterData.QUIZ:CaelumChapterData.PRACTICE);
            break;
        case CaelumChapterData.QUIZ:
            if(choice==1)Correct++;
            Page++;
            if(Page>=CaelumChapterData.QUESTIONS)
                Change(user,Correct==CaelumChapterData.QUESTIONS?CaelumChapterData.WARNING:CaelumChapterData.PRACTICE);
            break;
        case CaelumChapterData.PRACTICE:
            if(choice!=1)return;
            Page++;
            if(Page>=CaelumChapterData.QUESTIONS)Change(user,CaelumChapterData.WARNING);
            break;
        case CaelumChapterData.WARNING:
            scene.ChapterSet.Meet(user);
            Change(user,CaelumChapterData.MEETING);
            break;
        case CaelumChapterData.MEETING:
            if(Page<CaelumChapterData.DELEGATES)Page++;
            else
            {
                Change(user,CaelumChapterData.SORTIE);
                scene.ChapterSet.Attack(user);
            }
            break;
        case CaelumChapterData.FALL:
            if(Page==0){Page++;return;}
            Change(user,CaelumChapterData.WAKE);
            TravelTo(user,"MAP01");
            break;
        case CaelumChapterData.WAKE:
            if(level.MapName!="MAP01")return;
            if(Page==0){Page++;return;}
            Change(user,CaelumChapterData.GUIDES);
            break;
        case CaelumChapterData.GUIDES:
            if(Page==0)return;
            if(Page<=CaelumChapterData.DELEGATES && choice==2)Page+=CaelumChapterData.DELEGATES;
            else Change(user,Step);
            break;
        case CaelumChapterData.SEWER:
            if(level.MapName=="MAP02")Change(user,CaelumChapterData.MAZE);
            break;
        case CaelumChapterData.SHELTER:
            if(Page<2){Page++;return;}
            Welcomed=true;Change(user,CaelumChapterData.CITY);
            break;
        case CaelumChapterData.VICTORY:
            if(level.MapName!="MAP03")return;
            if(choice==2){Change(user,CaelumChapterData.CITY);Returned=true;return;}
            Change(user,CaelumChapterData.RUINS);InRuins=true;
            TravelTo(user,"CALANUS");
            break;
        case CaelumChapterData.EPILOGUE:
            if(Page<2){Page++;return;}
            Completed=true;InRuins=false;Change(user,CaelumChapterData.FINISHED);
            TravelTo(user,"MAP03");
            break;
        }
    }

    void Fall(CaelumPlayer user)
    {
        if(Step!=CaelumChapterData.SORTIE)return;
        let scene=CaelumMainM00QuestController(EventHandler.Find("CaelumMainM00QuestController"));
        if(scene!=null && scene.ChapterSet!=null)scene.ChapterSet.FallTogether();
        user.CancelCombatBlockMode();user.CancelWeaponCharge();user.CancelRangedAim();
        user.A_SetBlend("Black",1,CaelumConstants.MAIN_M00_AWAKEN_FADE_TICS);
        Change(user,CaelumChapterData.FALL);
    }

    bool Guide(CaelumPlayer user,CaelumAnchoredResident speaker)
    {
        if(level.MapName!="MAP01" || !speaker.StoryAnchored)return false;
        int id=CaelumMainM00SocialDialogue.GetResidentId(speaker);
        if(id<0 || id>=CaelumChapterData.DELEGATES)return false;
        speaker.Angle=speaker.AngleTo(user);
        if(Step!=CaelumChapterData.GUIDES)
        {
            CaelumNotifications.Notify(user,StringTable.Localize("CA_CH_AFTER_GUIDES",false));
            return true;
        }
        if(id==CaelumConstants.MAIN_M00_RESIDENT_ARGENTO && user.FindInventory("CaelumSilverKey")==null)
        {
            let key=CaelumWeightedKey(speaker.FindInventory("CaelumSilverKey"));
            if(key==null)return false;
            speaker.RemoveInventory(key);
            if(!user.PrepareNativeKeyPickup(key)){key.AttachToOwner(speaker);return true;}
            key.AttachToOwner(user);user.OnNativeInventoryChanged();
            CaelumMainM00RuloTrial.SetArenaDoors(false,true);
        }
        Seen|=1<<id;
        Change(user,Step,id+1);
        return true;
    }

    void Mansion(CaelumPlayer user,CaelumPersistentCharacterState r,CaelumMainM00QuestController scene)
    {
        if(Step==CaelumChapterData.WAKE)
        {
            if(!r.HasMainM00Flag(CaelumConstants.MAIN_M00_FLAG_UNKNOWN_VOICE_HEARD))
            {
                user.BeginMainM00Prologue();
                user.RecordMainM00UnknownVoiceHeard();
                Change(user,Step,Page);
                user.A_SetBlend("Black",0,1);
            }
            return;
        }
        if(Step==CaelumChapterData.GUIDES && Page==0 && user.FindInventory("CaelumSilverKey")!=null
           && CaelumMainM00RuloTrial.InArena(user) && scene.TrialBull!=null)
        {
            r.SetMainM00Flag(CaelumConstants.MAIN_M00_FLAG_BULL_STARTED);
            r.QuestStage[0]=CaelumConstants.MAIN_M00_STATE_RULO_ACTIVE;
            r.SetQuestObjectiveProgress(0,CaelumConstants.MAIN_M00_OBJECTIVE_DEFEAT_BULL,0,1);
            Change(user,CaelumChapterData.TRIAL);
            CaelumMainM00RuloTrial.SetArenaDoors(true);
            scene.TrialBull.PrepareEncounter(user);
            CaelumAutosaveEvents.Checkpoint(user);
        }
        if(Step==CaelumChapterData.TRIAL && r.HasMainM00Flag(CaelumConstants.MAIN_M00_FLAG_BULL_DEFEATED))
        {
            BossFallen=true;
            r.SetQuestObjectiveProgress(0,CaelumConstants.MAIN_M00_OBJECTIVE_DEFEAT_BULL,1,1);
            if(!r.MagicBoxOwned)user.GrantMagicBoxFromPalomo(false);
            if(!CaelumMainM00FoolCapture.HasOwnedBox(user))return;
            r.SetMainM00Flag(CaelumConstants.MAIN_M00_FLAG_MAGIC_BOX_GRANTED);
            r.QuestStage[0]=CaelumConstants.MAIN_M00_STATE_BOX_RECEIVED;
            r.MainM00FoolRevealed=true;
            CaelumTarotDeckRules.Grant(user,false);
            Change(user,CaelumChapterData.FOOL);
            user.RefreshSocialJournalSnapshot();user.PersistCharacterState();
        }
        if(Step==CaelumChapterData.FOOL && r.HasTarotCard(CaelumConstants.TAROT_THE_FOOL))
            Change(user,CaelumChapterData.RETURNING);
    }

    static bool MandatoryTrialPassed(CaelumPersistentCharacterState r)
    {
        let c=Read(r.Owner);
        return c!=null && c.BossFallen && r.HasMainM00Flag(CaelumConstants.MAIN_M00_FLAG_BULL_DEFEATED);
    }

    static bool Guest(CaelumPlayer user,int house)
    {
        let c=Read(user);
        return c!=null && c.Welcomed && !c.SawBattle && !c.Completed && house==c.GuestHouse;
    }

    Default {Inventory.MaxAmount 1;Inventory.InterHubAmount 1;+INVENTORY.UNDROPPABLE +INVENTORY.UNCLEARABLE -INVENTORY.INVBAR}
    States {Spawn:TNT1 A -1;Stop;}
}

// Las referencias a cuerpos se guardan en cada mapa del hub. No viajan con la partida.
class CaelumChapterSet : Object play
{
    CaelumSceneFigure Captain, Host, Attacker, MeetingParty[4], Trial, Herald;
    CaelumChapterBeast Invader;
    bool Arranged, HomeReady, WasChasing, HiddenPlayer;
    CaelumSceneFigure TrainingBody;
    vector3 CaptainSpot;
    int LastHealth;

    void Meet(CaelumPlayer user)
    {
        // Desde la perspectiva del guardia se ve al capitán al fondo de la mesa.
        if(TrainingBody!=null)
        {
            TrainingBody.Destroy();TrainingBody=null;
            user.bInvisible=HiddenPlayer;
            if(!WasChasing)user.player.cheats&=~CF_CHASECAM;
        }
        CaelumChapter.Move(user,CaelumChapterData.Observer()-(user.UseRange,0,0),0);
        CaelumDiningWorld.Place(105,CaelumChapterData.Table(),2,0);
        let table=CaelumDiningWorld.Find(105);
        for(int i=0;i<CaelumChapterData.DELEGATES;i++)
        {
            let chair=table==null?null:table.Chairs[i];
            let visitor=CaelumSceneFigure.Place(CaelumChapterData.Role(i),
                chair!=null?chair.Pos:CaelumChapterData.Seat(i),chair!=null?chair.Angle+180:(i<2?270:90));
            MeetingParty[i]=visitor;
            if(visitor!=null)visitor.PlayClip(8);
        }
        Captain=CaelumSceneFigure.Place("CaelumSceneDomingo",
            CaelumChapterData.Table()+(CaelumChapterData.Foyer()-CaelumChapterData.Entrance()),180);
    }

    void Attack(CaelumPlayer user)
    {
        CaelumChapter.Move(user,CaelumChapterData.Entrance(),180);
        vector3 flank=CaelumChapterData.Entrance()-CaelumChapterData.Foyer();
        CaptainSpot=user.Pos+(flank.X/2,flank.X/2,0);
        if(Captain!=null){Captain.SetOrigin(CaptainSpot,false);Captain.Angle=180;Captain.PlayClip(18);}
        // El invasor usa el mismo ataque real que el guardián del reflejo.
        Invader=CaelumChapterBeast(Actor.Spawn("CaelumChapterBeast",user.Pos+flank,NO_REPLACE));
        if(Invader!=null)
        {
            Invader.Target=user;Invader.SetStateLabel("See");
            Attacker=CaelumSceneFigure.Fit(Invader,"CaelumSceneMinotaur");
            LastHealth=Invader.health;
        }
    }

    void FallTogether()
    {
        if(Captain!=null)Captain.PlayClip(6);
        if(Invader!=null){Invader.bShootable=false;Invader.Vel=(0,0,0);Invader.Target=null;}
    }

    void Before(CaelumChapter chapter,CaelumPlayer user)
    {
        if(!Arranged)
        {
            Arranged=true;
            chapter.EquipSword(user);
            chapter.Change(user,CaelumChapterData.OFFER);
        }
        if(chapter.Step==CaelumChapterData.PRACTICE && TrainingBody==null)
        {
            WasChasing=(user.player.cheats&CF_CHASECAM)!=0;
            HiddenPlayer=user.bInvisible;
            TrainingBody=CaelumSceneFigure.Fit(user,"CaelumSceneDomingo");
            if(TrainingBody!=null)user.player.cheats|=CF_CHASECAM;
        }
        if(chapter.Step!=CaelumChapterData.SORTIE)return;
        if(Captain!=null && Invader!=null)
        {
            Captain.Angle=Captain.AngleTo(Invader);
            Captain.PlayClip(Invader.Distance2D(Captain)<=user.UseRange?3:18);
        }
        if(Invader==null || Invader.health<=0 || Invader.health<LastHealth)
            chapter.Fall(user);
        else LastHealth=Invader.health;
    }

    void Limbo(CaelumMainM00QuestController scene)
    {
        if(!Arranged)
        {
            scene.EnsureResidentRegistry();
            bool ready=true;
            for(int i=0;i<CaelumChapterData.DELEGATES;i++)
            {
                let resident=scene.StoryResidents[i];
                if(resident==null){ready=false;continue;}
                if(MeetingParty[i]==null)MeetingParty[i]=CaelumSceneFigure.Fit(resident,CaelumChapterData.Role(i));
            }
            if(scene.TrialBull!=null && Trial==null)
            {
                scene.TrialBull.SetTag("$CA_CH_MINOTAUR");
                Trial=CaelumSceneFigure.Fit(scene.TrialBull,"CaelumSceneMinotaur");
            }
            Arranged=ready && Trial!=null;
        }
    }

    void Maze(CaelumChapter chapter,CaelumPlayer user)
    {
        if(chapter.Step==CaelumChapterData.RETURNING)
        {
            let record=user.GetPersistentCharacterState(false);
            if(record!=null)record.MainM00SewerVoiceHeard=true;
            chapter.Change(user,CaelumChapterData.SEWER);
            user.A_SetBlend("Black",0,1);
        }
        if(Arranged)return;
        // El TID identifica únicamente al guardián colocado por el mapa.
        let old=ActorIterator.Create(43799,"CaelumZupayColossus").Next();
        if(old!=null)
        {
            Invader=CaelumChapterBeast(Actor.Spawn("CaelumChapterBeast",old.Pos,NO_REPLACE));
            if(Invader!=null)
            {
                Invader.Angle=old.Angle;
                old.Destroy();
                Invader.ChangeTid(43799);
                Attacker=CaelumSceneFigure.Fit(Invader,"CaelumSceneMinotaur");
            }
        }
        Arranged=true;
    }

    void Port(CaelumChapter c,CaelumPlayer user)
    {
        let port=CaelumPortSiege.Get();
        if(port==null)return;
        if(c.Completed)return;
        if(port.Victory)
        {
            // La batalla también puede terminar mientras el viajero está ausente.
            c.SawBattle=true;
            if(Captain!=null)Captain.bInvisible=true;
            if(!c.Returned && c.Step!=CaelumChapterData.VICTORY)c.Change(user,CaelumChapterData.VICTORY);
            return;
        }
        if(port.SiegeStarted)
        {
            if(!c.SawBattle)
            {
                c.SawBattle=true;
                c.Change(user,CaelumChapterData.SIEGE);
                if(Captain!=null)Captain.bInvisible=true;
            }
            if(Herald==null && port.Boss!=null && port.Boss.Body!=null && !port.BossRetreated)
                Herald=CaelumSceneFigure.Fit(port.Boss.Body,"CaelumSceneZupay");
        }
        else if(!c.SawBattle && !c.Welcomed && c.Step!=CaelumChapterData.SHELTER)
        {
            vector3 point=user.Pos+AngleToVector(user.Angle,user.UseRange);
            Captain=CaelumSceneFigure.Place("CaelumSceneDomingo",point,user.Angle+180);
            c.Change(user,CaelumChapterData.SHELTER);
        }
        if(c.Welcomed && Captain!=null)Captain.bInvisible=true;
    }

    static vector3 AngleToVector(double yaw,double size)
    {return (cos(yaw)*size,sin(yaw)*size,0);}

    void Update(CaelumMainM00QuestController scene,CaelumPlayer user,CaelumChapter c)
    {
        let r=user.GetPersistentCharacterState(false);
        if(r==null || user.health<=0 || user.CreationWizardOpen)return;
        if(level.MapName=="CAPRE"){Before(c,user);return;}
        if(level.MapName=="MAP01")
        {
            if(c.Step==CaelumChapterData.OFFER){c.TravelTo(user,"CAPRE");return;}
            Limbo(scene);
            c.Mansion(user,r,scene);
        }
        if(level.MapName=="MAP02")Maze(c,user);
        if(level.MapName=="MAP03")Port(c,user);
        if(level.MapName=="CALANUS" && c.Step==CaelumChapterData.RUINS)
        {
            if(!Arranged)
            {
                Host=CaelumSceneFigure.Place("CaelumScenePalomo",CaelumChapterData.Foyer(),180);
                let debris=Actor.Spawn("CaelumChapterDebris",CaelumChapterData.Foyer(),NO_REPLACE);
                if(debris!=null)debris.Angle=90;
                Arranged=true;
            }
            if(Host!=null && user.Distance2D(Host)<=user.UseRange && user.CheckSight(Host)
                && CaelumUseGeometry.AimedAt(user,Host)
                && (user.player.cmd.buttons&BT_USE))c.Change(user,CaelumChapterData.EPILOGUE);
        }
        if(!HomeReady && c.Welcomed && !c.SawBattle && CaelumChapter.Guest(user,CaelumHouseHubData.HouseForMap(level.MapName)))
        {
            Captain=CaelumSceneFigure.Place("CaelumSceneDomingo",CaelumCityData.TablePosition(c.GuestHouse)
                +(CaelumChapterData.Foyer()-CaelumChapterData.Entrance()),180);
            HomeReady=true;
        }
    }
}

// La embestida comparte los costes y la anticipación del perfil de cornada.
class CaelumChapterBeast : CaelumBull
{
    bool Woken;
    override void Tick()
    {
        let c=CaelumChapter.Active();
        if(level.MapName=="CAPRE" && c!=null && c.Step!=CaelumChapterData.SORTIE)return;
        if(level.MapName=="MAP02" && !Woken)
        {
            let gate=CaelumMazeBarredGate(ActorIterator.Create(CaelumConstants.PRISONER_BOSS_GATE_TID,"CaelumMazeBarredGate").Next());
            if(gate!=null && !gate.Opened){Target=null;Vel=(0,0,0);return;}
            Woken=true;
        }
        Super.Tick();
    }
    override void Die(Actor source,Actor inflictor,int dmgflags,Name meansOfDeath)
    {
        Super.Die(source,inflictor,dmgflags,meansOfDeath);
        let c=CaelumChapter.Active();
        if(c!=null && level.MapName=="MAP02" && health<=0)
        {
            c.MinotaurKilled=true;
            if(c.Owner!=null && c.Owner.player!=null)c.HintUntil=level.time+CaelumNotifications.Duration(c.Owner);
        }
    }
    Default { Tag "$CA_CH_MINOTAUR"; }
}
