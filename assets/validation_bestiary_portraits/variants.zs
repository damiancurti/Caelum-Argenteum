version "4.14.2"

class CA980VariantCamera : Actor
{
    Default { +NOINTERACTION +NOGRAVITY }
    States { Spawn: TNT1 A -1; Stop; }
}

class CA980SlamTarget : Actor
{
    Default { Radius 14; Height 56; Health 100; +SHOOTABLE +INVULNERABLE +NOGRAVITY +NOBLOCKMAP }
    States { Spawn: TNT1 A -1; Stop; }
}

class CA980VariantProbe : EventHandler
{
    Actor body, eye, mark;
    int subject, pose, track, lastFrame;
    CaelumSummoningEffect bond;

    void SetupHunt()
    {
        let events = CaelumStandaloneMatchEvents(StaticEventHandler.Find('CaelumStandaloneMatchEvents'));
        if (!events.Store)
        {
            events.Store = CaelumStandaloneMatchStore(Actor.Spawn('CaelumStandaloneMatchStore',(0,0,0),NO_REPLACE));
            events.Store.Match = new('CaelumStandaloneMatch');
            events.Store.Match.Revision = 2;
        }
        if (!events.Store.Match.Hunt) events.Store.Match.Hunt = new('CaelumTarotHunt');
    }

    void CreateSubject()
    {
        if (bond) { bond.Destroy(); bond=null; }
        if (body) { body.Destroy(); body=null; }
        if (subject==3) SetupHunt();
        static const name types[] = {'CaelumZupayColossus','CaelumPortCommander','CaelumSummonedZupay','CaelumHuntGuardian','CaelumMandinga','CaelumRamTrialOperator','CaelumGiantRat'};
        body=Actor.Spawn(types[subject],(0,0,0),NO_REPLACE);
        if (subject==2)
        {
            let owner=players[0].mo;
            bond=CaelumSummoningEffect(Actor.Spawn('CaelumSummoningEffect',owner.pos,NO_REPLACE));
            bond.AttachToOwner(owner);
            bond.Revision=CaelumSummoning.REVISION; bond.RemainingTics=1000;
            bond.Power=1; bond.Body=CaelumSummonedZupay(body);
            bond.Body.Binding=bond; bond.Body.SummonPower=1;
        }
    }

    void FrameCamera(double height)
    {
        if (!eye) eye=Actor.Spawn('CA980VariantCamera',(0,0,0),NO_REPLACE);
        eye.SetOrigin((height*2.22,-height*.75,height*.48-8),false);
        eye.angle=161.5; eye.pitch=0; players[0].camera=eye;
    }

    override void WorldTick()
    {
        if (track<=0 || !body) return;
        if (track==90)
        {
            let boss=CaelumZupayColossus(body);
            if (!mark) mark=Actor.Spawn('CA980SlamTarget',(0,-35,0),NO_REPLACE);
            boss.Angle=270; boss.Target=mark; boss.CurrentCombatAir=boss.MaximumCombatAir;
            boss.SetOrigin((0,0,0),false); boss.Vel=(0,0,0);
            mark.SetOrigin((0,-35,0),false); mark.Vel=(0,0,0);
            CaelumVisualPerception.Evidence(boss).GetMemory().Remember(mark,mark.Pos,level.time,boss);
            boss.SetState(boss.FindState("AbsentMeleePrepare"));
        }
        if (body.Sprite==body.GetSpriteIndex("ZSLM") && lastFrame!=body.Frame)
        {
            lastFrame=body.Frame;
            Console.Printf("CA980_CYCLE %d %d",subject,body.Frame);
        }
        track--;
    }

    override void NetworkProcess(ConsoleEvent event)
    {
        if (event.Name=="ca980cycle")
        {
            subject=event.Args[0]; CreateSubject();
            track=95; lastFrame=-1;
            return;
        }
        if (event.Name=="ca980trace")
        {
            if (body && !body.bDestroyed)
                Console.Printf("CA980_FRAME %d %d %s %d %d %d %d",subject,pose,body.GetClassName(),body.Sprite,body.Frame,
                    body.Sprite==body.GetSpriteIndex("ZSLM"),body.Sprite==body.GetSpriteIndex("ZUPY"));
            return;
        }
        if (event.Name!="ca980pose") return;
        subject=event.Args[0]; pose=event.Args[1]; CreateSubject();
        double height=body.Height;
        body.angle=0;
        if (pose==0)
        {
            State idle=body.FindState("IdleBreathing");
            body.SetState(idle?idle:body.SpawnState,true); body.Tics=-1;
        }
        else if (pose==1) { body.SetState(body.SeeState,true); body.Tics=-1; }
        else if (pose==2 || pose==3 || pose==4)
        {
            State wind=body.FindState("AbsentMeleePrepare");
            if (!wind) wind=body.MeleeState;
            if (pose==4 && subject<4) wind=body.FindState("AbsentMeleeRecovery");
            body.SetState(wind,true);
            body.Tics=subject<4?(pose==2?39:pose==3?7:27):4;
        }
        else if (pose==5)
        {
            State cast=body.FindState("AbsentMagicPrepare");
            body.SetState(cast?cast:body.FindState("Pain"),true); body.Tics=-1;
        }
        else
        {
            body.health=0;
            body.Die(null,null,0,'None');
            if (subject==2 || subject==3)
            {
                let images=ThinkerIterator.Create('CaelumSummonDeathImage');
                body=Actor(images.Next());
                if (!body) return;
            }
            State fall=body.CurState;
            if (pose==7) { fall=fall.NextState.NextState; }
            if (pose==8) { fall=fall.NextState.NextState.NextState.NextState.NextState; }
            body.SetState(fall,true); body.Tics=-1;
        }
        FrameCamera(height);
    }
}
