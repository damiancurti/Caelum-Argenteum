version "4.14.2"
class AttackMotionVisitor : DoomPlayer { override void GiveDefaultInventory(){} }
class AttackMotionDisplay : Actor
{
    Default { +NOGRAVITY +NOBLOCKMAP }
    States { Spawn: TNT1 A -1; Stop; }
}
class AttackMotionTarget : Actor
{
    Default { Radius 14; Height 56; Health 100000000; +SHOOTABLE +SOLID +NOGRAVITY +NODAMAGETHRUST }
    States { Spawn: TNT1 A -1; Stop; }
}
class AttackMotionReview : EventHandler
{
    CaelumCombatActor bodies[72];
    Actor marks[72];
    int masks[72], contact[72], released[72], cycled[72], targetHealth[72], markers[72], mode, age;
    bool active;

    static Class<Actor> TypeFor(int i)
    {
        if(i==17)return 'CaelumMandinga';
        if(i==18 || i==71)return 'CaelumZupayColossus';
        if(i<58)return CaelumBestiaryData.ActorClass(i);
        static const Name extra[]={"CaelumGiantRat","CaelumArgento","CaelumCaella","CaelumRonnie","CaelumRulo",
            "CaelumPrisonerUnitario","CaelumPrisonerFederal","CaelumPrisonerBestia","CaelumPrisonerTarot",
            "CaelumPortDefender","CaelumTravelBandit","CaelumTravelCarbineBandit","CaelumCompanionSubcaptain","CaelumPortCommander"};
        return (Class<Actor>)(extra[i-58]);
    }
    override void WorldThingSpawned(WorldEvent e)
    {
        if(!active || !(e.Thing is 'CaelumActorProjectile'))return;
        for(int i=0;i<72;i++)if(bodies[i]!=null && e.Thing.target==bodies[i])released[i]++;
    }
    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name=="attack961_display")
        {
            let viewer=players[0].mo;
            viewer.SetOrigin((0,-157,0),false);viewer.Angle=90;viewer.Pitch=1;
            static const int pose[]={0,2,4,6};
            for(int j=0;j<4;j++)
            {
                let sample=Actor.Spawn("AttackMotionDisplay",((j-1.5)*65,0,0),NO_REPLACE);
                sample.A_ChangeModel('CaelumMandinga');
                sample.Scale=GetDefaultByType('CaelumMandinga').Scale;
                sample.Angle=312;sample.Sprite=sample.GetSpriteIndex(e.Args[0]==0?"BAMT":"BACT");sample.Frame=pose[j];
            }
            return;
        }
        if(e.Name!="attack961_begin")return;
        mode=e.Args[0];age=0;active=true;
        for(int i=0;i<72;i++)
        {
            if(mode!=0 && (i==58 || (i>=67 && i<=70)))continue;
            vector3 at=((i%10)*290-1300,(i/10)*290-850,0);
            let body=CaelumCombatActor(Actor.Spawn(TypeFor(i),at,NO_REPLACE));
            let mark=Actor.Spawn("AttackMotionTarget",at+(35,0,0),NO_REPLACE);
            if(body==null || mark==null){Console.Printf("ATTACK961 FAIL spawn %d",i);continue;}
            bodies[i]=body;marks[i]=mark;targetHealth[i]=mark.health;
            FrameMarker(i);
        }
        let visitor=players[0].mo;
        visitor.bInvulnerable=true;visitor.bShootable=false;
        let portrait=bodies[17];
        visitor.SetOrigin(portrait.pos+(62,-100,0),false);visitor.Angle=visitor.AngleTo(portrait);visitor.Pitch=0;
    }
    void FrameMarker(int i)
    {
        let body=bodies[i];
        markers[i]=body.GetSpriteIndex((i==18 || i==71)?(mode!=0?"ZUPY":"ZSLM"):mode!=0?"BACT":i==58?"RABT":"BAMT");
    }
    void BeginCycles()
    {
        for(int i=0;i<72;i++)
        {
            let body=bodies[i];let mark=marks[i];if(body==null || mark==null)continue;
            vector3 at=((i%10)*290-1300,(i/10)*290-850,0);
            // Los cautivos sólo combaten tras su extracción; se conserva ese requisito normal.
            let resident=CaelumAnchoredResident(body);
            if(resident!=null && resident.IsEscortPrisoner())resident.EscortPrisonerPort=true;
            body.SetOrigin(at,false);body.Vel=(0,0,0);mark.SetOrigin(at+(35,0,0),false);
            body.Target=mark;body.Angle=0;body.CurrentCombatAir=body.MaximumCombatAir;
            CaelumVisualPerception.Evidence(body).GetMemory().Remember(mark,mark.Pos,level.time,body);
            State wind=mode==0?body.MeleeState:body.MissileState;
            if(i==0 || i==17 || i==63 || i==67)
                Console.Printf("ATTACK961 SETUP mode=%d i=%d hp=%d range=%d melee=%d identified=%d wait=%d air=%.2f/%.2f",
                    mode,i,body.health,body.WithinAttackRange(mode!=0),body.CheckMeleeRange(),
                    CaelumVisualPerception.Identify(body,mark),body.RecoveryPhase,body.CurrentCombatAir,body.MaximumCombatAir);
            body.SetState(wind);
            if(i==0 || i==17 || i==63 || i==67)
                Console.Printf("ATTACK961 START i=%d prepare=%d ticks=%d duration=%.2f waiting=%d weapon=%d",i,
                    body.CurState==wind,body.Tics,body.WeaponCycleTics,body.AttackResourceWaiting,body.AttackResourceWeapon);
        }
    }
    override void WorldTick()
    {
        if(!active)return;
        age++;
        if(age<15)return;
        if(age==15){BeginCycles();return;}
        for(int i=0;i<72;i++)
        {
            let b=bodies[i];if(b==null || cycled[i]!=0)continue;
            FrameMarker(i);
            State wind=mode==0?b.MeleeState:b.MissileState;
            State recover=wind.NextState.NextState;
            if(i==18 || i==71)
            {
                wind=mode==0?b.FindState("AbsentMeleePrepare"):b.FindState("AbsentMagicPrepare");
                recover=mode==0?b.FindState("AbsentMeleeRecovery"):b.FindState("AbsentMagicRecovery");
            }
            if(b.CurState==wind || b.CurState==recover || ((i==18 || i==71) && mode==1 && b.Sprite==markers[i] && b.Frame>=12 && b.Frame<=17))
            {
                if(((i>=59 && i<=70) || b.Sprite==markers[i]) && b.Frame>=0 && b.Frame<30)
                    masks[i]|=1<<b.Frame;
                if(b.CurState==recover && contact[i]==0)
                {
                    contact[i]=age;
                    Console.Printf("ATTACK961 CONTACT %d %d %d %d %d",mode,i,age,b.Frame,targetHealth[i]-marks[i].health);
                }
            }
            else cycled[i]=age;
            if(cycled[i]!=0 || age>=280)
            {
                Console.Printf("ATTACK961 END %d %d %d %d %d %d %d",mode,i,masks[i],contact[i],cycled[i],released[i],targetHealth[i]-marks[i].health);
                b.Destroy();marks[i].Destroy();bodies[i]=null;
            }
        }
        if(age>=280){active=false;Console.Printf("ATTACK961 DONE %d",mode);}
    }
}
