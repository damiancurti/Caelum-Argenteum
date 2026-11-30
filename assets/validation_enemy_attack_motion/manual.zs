// This review stage supplies the missing encounter owner for the two Zupay variants.
class AttackShowSummon : CaelumSummonedZupay
{
    override bool HasValidBinding() { return true; }
    override void PostBeginPlay() { SummonPower=1; Super.PostBeginPlay(); }
}
class AttackShowGuardian : CaelumHuntGuardian
{
    override bool HasValidBinding() { return true; }
}
class AttackShowCaster : CaelumPlayer
{
    override void PostBeginPlay() {}
    override void Tick() {}
    Default { +NOINTERACTION +INVISIBLE }
}
class AttackShow : EventHandler
{
    const COUNT=91;
    int slot, mode, age;
    bool running, trace;
    int lastPose;
    CaelumCombatActor performer;
    Actor target;
    CaelumPlayer caster;
    Inventory link;
    String caption;

    Class<Actor> ActorType()
    {
        if(slot<72)return AttackMotionReview.TypeFor(slot);
        static const Name extras[]={"CaelumBull","CaelumM00Bull","AttackShowSummon","AttackShowGuardian","CaelumTarotAutomaton"};
        if(slot<77)return (Class<Actor>)(extras[slot-72]);
        return 'CaelumTarotClone';
    }

    void Select()
    {
        if(performer!=null)performer.Destroy();
        if(target!=null)target.Destroy();
        if(link!=null)link.Destroy();
        let visitor=players[0].mo;
        visitor.bShootable=false;visitor.bInvulnerable=true;
        if(caster==null)caster=CaelumPlayer(Actor.Spawn('AttackShowCaster',(900,1000,0),NO_REPLACE));
        performer=CaelumCombatActor(Actor.Spawn(ActorType(),(0,0,0),NO_REPLACE));
        if(performer==null)return;
        let resident=CaelumAnchoredResident(performer);
        if(resident!=null && resident.IsEscortPrisoner())resident.EscortPrisonerPort=true;
        let robot=CaelumTarotAutomaton(performer);
        if(robot!=null)
        {
            robot.Prepare();robot.Caster=caster;robot.bDormant=false;
            link=Inventory(Actor.Spawn('CaelumAutomatonLink',(1000,1000,0),NO_REPLACE));
            robot.Binding=CaelumAutomatonLink(link);robot.RemainingTics=3600;
        }
        let clone=CaelumTarotClone(performer);
        if(clone!=null)
        {
            int identity=(slot-77)/2;
            clone.Caster=caster;clone.RemainingTics=3600;
            link=Inventory(Actor.Spawn('CaelumMoonState',(1000,1000,0),NO_REPLACE));
            clone.Binding=CaelumMoonState(link);
            clone.Look=new('CaelumCharacterProfile');
            clone.Look.Race=identity==0?CaelumConstants.RACE_HUMAN:identity==1?CaelumConstants.RACE_GOBLIN:
                identity==2?CaelumConstants.RACE_CAELITH:CaelumConstants.RACE_BEAST_MAN;
            clone.Look.BeastForm=Max(0,identity-3);clone.Look.Sex=(slot-77)%2;
            clone.Head=CaelumMoonHead(Actor.Spawn('CaelumMoonHead',clone.Pos,NO_REPLACE));
            if(clone.Head!=null)clone.Head.master=clone;
        }
        if(slot<77 && mode>1)mode=0;
        if(slot==69)mode=1;
        bool carbine=mode==1 && (slot==67 || slot==69 || slot==70);
        if(mode==1 && performer.MissileState==null && !carbine && slot<77)mode=0;
        double gap=carbine?110:performer.Radius+15;
        target=Actor.Spawn('AttackMotionTarget',(gap,0,0),NO_REPLACE);
        double distance=Clamp(performer.Height*1.65,34,300);
        visitor.SetOrigin((distance*.55,-distance,0),false);visitor.ClearInterpolation();
        visitor.Angle=visitor.AngleTo(performer);visitor.Pitch=0;
        visitor.ViewHeight=performer.Height*.58;visitor.player.ViewHeight=visitor.ViewHeight;
        String label=performer.GetTag();
        if(slot==69)label="Bandido con carabina";
        if(slot==71)label="Comandante del puerto";
        if(slot==73)label="Toro de la prueba del pr?logo";
        if(slot==75)label="Guardi?n de la cacer?a";
        if(slot>=77)
        {
            static const String kinds[]={"humano","duende","caelith","lobo","oso","puma","jaguar"};
            label=String.Format("Clon de la Luna - %s %s",kinds[(slot-77)/2],(slot-77)%2?"F":"M");
        }
        caption=String.Format("%02d/%d   %s   |   %s",slot+1,COUNT,label,carbine?"Carabina":mode==2?"Espada":mode==0?"Cuerpo a cuerpo":"Magia");
        Console.Printf("ATTACK_SHOW %d %d %s",slot+1,mode,caption);
        age=0;lastPose=-1;running=true;
    }

    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name=='attack961_trace'){trace=true;return;}
        if(e.Name=='attack961_show')slot=Clamp(e.Args[0]-1,0,COUNT-1);
        else if(e.Name=='attack961_step')slot=(slot+COUNT+e.Args[0])%COUNT;
        else if(e.Name=='attack961_switch')mode=slot>=77?(mode+1)%3:1-mode;
        else if(e.Name!='attack961_repeat')return;
        Select();
    }

    override void WorldTick()
    {
        if(!running || performer==null || target==null)return;
        if(++age>=175){Select();return;}
        if(trace && age>10 && lastPose!=performer.Frame)
        {
            Console.Printf("ATTACK_SHOW_FRAME %d %d %d %d",slot+1,mode,age,performer.Frame);lastPose=performer.Frame;
        }
        if(age!=10)return;
        performer.SetOrigin((0,0,0),false);performer.Vel=(0,0,0);performer.Angle=0;
        performer.target=target;performer.CurrentCombatAir=performer.MaximumCombatAir;
        CaelumVisualPerception.Evidence(performer).GetMemory().Remember(target,target.Pos,level.time,performer);
        let guard=CaelumPortDefender(performer);
        if(mode==1 && guard!=null)
        {
            if(guard.Carbine==null)guard.Carbine=new('CaelumCityCarbine');
            guard.Carbine.Initialize(guard);guard.Carbine.Attack(guard,target);
            return;
        }
        let robot=CaelumTarotAutomaton(performer);
        if(robot!=null){robot.AttackProgress=0;robot.StrikeResolved=false;robot.AttackDuration=robot.MaceDuration();}
        let clone=CaelumTarotClone(performer);
        if(clone!=null && mode!=0)
        {
            clone.InitializeUniformFolkloreProfile(6);
            clone.Companion=new('CaelumCompanionBond');clone.Companion.Body=clone;
            clone.Companion.Loadout=new('CaelumCompanionLoadout');let loadout=clone.Companion.Loadout;
            loadout.Initialize(clone);
            let item=loadout.Tools.Grant(mode==1?CaelumConstants.WEAPON_TYPE_STATUETTE:CaelumConstants.WEAPON_TYPE_SWORD,CaelumConstants.EQUIPMENT_SIZE_M);
            item.EssenceType=CaelumConstants.ESSENCE_FIRE;item.Equipped=true;
            loadout.SelectedWeapon=item;loadout.ManualWeapon=true;loadout.Tools.Melee=item;
            clone.CurrentCombatAir=clone.MaximumCombatAir;clone.CurrentCombatAnima=clone.MaximumCombatAnima;
            bool began=loadout.TryAttack();
            Console.Printf("ATTACK_SHOW_CLONE %d %d %d",slot+1,mode,began);
            return;
        }
        State attack=mode==0?performer.MeleeState:performer.MissileState;
        if(attack!=null)performer.SetState(attack);
    }

    override void RenderOverlay(RenderEvent e)
    {
        if(!running)return;
        Screen.DrawText(SmallFont,Font.CR_GOLD,320-SmallFont.StringWidth(caption)/2,12,caption,
            DTA_VirtualWidth,640,DTA_VirtualHeight,360,DTA_KeepRatio,true);
        String help="Izq/Der: personaje    Arriba/Abajo: ataque    Espacio: repetir";
        Screen.DrawText(SmallFont,Font.CR_WHITE,320-SmallFont.StringWidth(help)/2,336,help,
            DTA_VirtualWidth,640,DTA_VirtualHeight,360,DTA_KeepRatio,true);
    }
}
