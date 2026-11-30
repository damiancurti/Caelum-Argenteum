version "4.14.2"

class ResidentVisitor978 : DoomPlayer {override void GiveDefaultInventory(){}}

class ResidentCamera978 : Actor
{
    Default { +NOGRAVITY +NOBLOCKMAP +NOINTERACTION }
    States { Spawn: TNT1 A -1; Stop; }
}

class ResidentTarget978 : Actor
{
    Default { Health 1000000; Radius 14; Height 56; +SOLID +SHOOTABLE +NODAMAGETHRUST }
    States { Spawn: TNT1 A -1; Stop; }
}

class ResidentReview978 : EventHandler
{
    Actor subjects[9], marks[9], camera;
    int group, card, phaseId, age;
    bool frozenCard, live, initialized;

    static Class<Actor> Kind(int g,int i)
    {
        static const Name families[]={"CaelumArgento","CaelumCaella","CaelumRonnie","CaelumRulo",
            "CaelumPrisonerUnitario","CaelumPrisonerFederal","CaelumPrisonerBestia","CaelumPrisonerTarot","CaelumPalomo"};
        static const Name variants[]={"CaelumPassiveArgento","CaelumPassiveCaella","CaelumPassiveRonnie","CaelumPassiveRulo",
            "CaelumDiagnosticNonExplosiveShooter","CaelumDiagnosticExplosiveShooter","CaelumScheduledWorker","CaelumHuntPalomo"};
        return g==1?(Class<Actor>)(variants[i]):(Class<Actor>)(families[i]);
    }

    static String SpriteName(int id)
    {
        static const String banks[]={@BANKS@};
        for(int i=0;i<@BANKCOUNT@;i++)if(Actor.GetSpriteIndex(banks[i])==id)return banks[i];
        return "?";
    }

    void ClearSubjects()
    {
        for(int i=0;i<9;i++)
        {
            if(subjects[i]!=null)subjects[i].Destroy();
            if(marks[i]!=null)marks[i].Destroy();
        }
    }

    void Stage(int groupId)
    {
        ClearSubjects();group=groupId;frozenCard=false;live=false;
        if(camera==null)camera=Actor.Spawn('ResidentCamera978',(0,-520,28),NO_REPLACE);
        camera.SetOrigin((0,-520,28),false);camera.Angle=90;camera.Pitch=0;players[0].camera=camera;
        let viewer=players[0].mo;
        viewer.SetOrigin((600,-650,0),false);viewer.bInvulnerable=true;viewer.bShootable=false;
        int count=group==1?8:group==2?0:9;
        for(int i=0;i<count;i++)
        {
            vector3 pos=((i-4)*80,0,0);
            let body=Actor.Spawn(Kind(group,i),pos,NO_REPLACE);
            subjects[i]=body;body.Angle=270;
            let resident=CaelumAnchoredResident(body);
            if(resident!=null && resident.IsEscortPrisoner())resident.EscortPrisonerPort=true;
            let palomo=CaelumPalomo(body);
            if(palomo!=null)
            {
                palomo.MerchantAnchored=true;palomo.WanderEnabled=false;
                palomo.NarrativeRevealInitialized=true;palomo.NarrativeRevealRequired=false;
            }
            marks[i]=Actor.Spawn('ResidentTarget978',pos+(0,-30,0),NO_REPLACE);
        }
        initialized=true;
    }

    static int TemplateFor(int g,int i)
    {
        static const int index[]={0,1,2,3,0,0,2,8};
        return g==1?index[i]:i;
    }

    void PaintCard()
    {
        if(group==2)
        {
            let pawn=CaelumStandalonePlayer(players[0].mo);if(pawn==null)return;
            static const String inputs[]={@ROLEBANKS@};
            static const int samples[]={@ROLEFRAMES@};
            bool hunter=card>=4*@ROLECOUNT@;
            int pose=card%@ROLECOUNT@;
            pawn.StandaloneRevision=1;pawn.StandaloneHunter=hunter;
            pawn.StandalonePreset=hunter?0:card/@ROLECOUNT@;
            pawn.SetOrigin((0,0,0),false);pawn.Angle=270;
            pawn.bInvisible=false;pawn.bNoSkin=true;
            pawn.Vel=hunter && card==4*@ROLECOUNT@+1?(0.8,0,0):(0,0,0);
            pawn.Sprite=CaelumAppearance.RegisteredSprite(inputs[pose]);pawn.Frame=samples[pose];
            pawn.ApplyCustomWorldVisual();
            return;
        }
        for(int i=0;i<9;i++)
        {
            let body=subjects[i];if(body==null)continue;
            body.SetOrigin(((i-4)*80,0,0),false);body.Angle=270;
            int id=TemplateFor(group,i);
            static const String draws[]={@CARDS@};
            String picture=draws[id*@MAX@+card];
            body.Sprite=body.GetSpriteIndex(picture.Left(4));
            body.Frame=picture.CharCodeAt(4)-65;
            body.bInvisible=false;body.Vel=(0,0,0);
        }
    }

    void Gear(int choice)
    {
        for(int i=0;i<8;i++)
        {
            let body=CaelumAnchoredResident(subjects[i]);if(body==null)continue;
            if(body.Companion==null)
            {
                body.Companion=new('CaelumCompanionBond');body.Companion.Body=body;
                body.Companion.Enlisted=true;body.Companion.Loadout=new('CaelumCompanionLoadout');
                body.Companion.Loadout.Initialize(body);
            }
            let loadout=body.Companion.Loadout;
            bool changed=true;
            if(choice==0)
            {
                if(loadout.SelectedWeapon!=null)changed=loadout.Toggle(loadout.SelectedWeapon);
            }
            else if(choice==1 || choice==2)
            {
                int kind=choice==1?CaelumConstants.WEAPON_TYPE_DAGGER:CaelumConstants.WEAPON_TYPE_SPEAR;
                int size=CaelumConstants.EQUIPMENT_SIZE_M;
                let item=loadout.Tools.Grant(kind,size);
                for(int n=0;n<7 && !loadout.Fits(item);n++)item.EquipmentSize=n;
                changed=loadout.Toggle(item);
            }
            let selected=loadout.SelectedWeapon;
            Console.Printf("RESIDENT978 gear %d %d %d %d %d",choice,i,changed,selected!=null?selected.ItemType:-1,loadout.ManualWeapon);
        }
    }

    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name=='resident_gear'){Gear(e.Args[0]);return;}
        if(e.Name=='resident_stage'){Stage(e.Args[0]);return;}
        if(e.Name=='resident_focus')
        {
            let subject=subjects[e.Args[0]];if(subject==null)return;
            double side=e.Args[1]!=0?1:-1;
            double distance=Max(66,subject.Height*1.65);
            camera.SetOrigin(subject.Pos+(distance*.29,distance*side,subject.Height*.56),false);
            camera.Angle=camera.AngleTo(subject);camera.Pitch=0;camera.ClearInterpolation();
            players[0].camera=camera;return;
        }
        if(e.Name=='resident_blank')
        {
            ClearSubjects();frozenCard=false;live=false;
            players[0].mo.SetOrigin((600,-650,0),false);return;
        }
        if(e.Name=='resident_card')
        {
            card=e.Args[0];frozenCard=true;live=false;
            for(int i=0;i<9;i++)if(subjects[i]!=null)
            {
                subjects[i].SetStateLabel("RestSeated");subjects[i].bDormant=true;
            }
            PaintCard(); Console.Printf("RESIDENT978 card %d %d",group,card);
            if(group==2)Console.Printf("RESIDENT978 role %d %s %d",card,SpriteName(players[0].mo.Sprite),players[0].mo.Frame);
            return;
        }
        if(e.Name=='resident_action')
        {
            int phase=e.Args[0];if(phase==0||phase==1||phase==2)Stage(0);
            phaseId=phase;age=0;live=true;frozenCard=false;return;
        }
        if(e.Name=='resident_log')
        {
            for(int i=0;i<9;i++)if(subjects[i]!=null)LogFrame(i);
            return;
        }
    }

    void LogFrame(int i)
    {
        let a=subjects[i];
        Console.Printf("RESIDENT978 tic %d %d %d %s %d %d %d %d",phaseId,age,i,SpriteName(a.Sprite),a.Frame,a.tics,
            a.health<=0,marks[i].health);
    }

    override void WorldTick()
    {
        if(!initialized)return;
        if(frozenCard){PaintCard();return;}
        if(!live)return;
        age++;
        if(age==10 && phaseId<3)
        {
            for(int i=0;i<9;i++)
            {
                let b=subjects[i];if(b==null)continue;
                if(phaseId==2)
                {
                    b.bInvulnerable=false;b.health=0;b.Die(null,null,0,'None');
                }
                else if(i==8){if(phaseId==0)b.SetStateLabel('Laugh');else b.SetStateLabel('Thought');}
                else
                {
                    let a=CaelumCombatActor(b);a.target=marks[i];a.Angle=a.AngleTo(marks[i]);
                    a.CurrentCombatAir=a.MaximumCombatAir;
                    CaelumVisualPerception.Evidence(a).GetMemory().Remember(marks[i],marks[i].Pos,level.time,a);
                    a.SetState(phaseId==0?a.MeleeState:a.MissileState);
                }
            }
        }
        if(age>=10 && age<=50)for(int i=0;i<9;i++)if(subjects[i]!=null)LogFrame(i);
    }
}
