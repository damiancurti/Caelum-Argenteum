// Only loaded in a disposable, scripted screening. Exercise the normal player
// dispatcher without giving it a projected frame or waiting on player input.
class MotionChecks : Object play
{
    static void Check(CaelumPlayer p, int expected)
    {
        p.UpdateWorldCarbineVisual();
        if(!p.VisualMotionBank || p.frame!=expected%26 || p.sprite!=CaelumPlayerMotion.BankSprite(expected))
            Console.Printf("DISPATCH MISMATCH expected=%d got=%d pose=%d",expected,p.frame,p.AppearancePose);
    }
    static void Run(CaelumPlayer p)
    {
        p.VisualGestureDuration=0;
        p.VisualWeaponKey=0;
        p.WeaponModel.Equipped=false;
        p.SetState(p.FindState('Spawn'),true);
        Check(p,CaelumPlayerMotion.Cycle(CaelumDomingoPilotFrames.IDLEBREATHING));
        p.SetState(p.FindState('See'),true);
        Check(p,CaelumPlayerMotion.Cycle(CaelumDomingoPilotFrames.WALK));
        p.SetState(p.FindState('Run'),true);
        Check(p,CaelumPlayerMotion.Cycle(CaelumDomingoPilotFrames.RUN));
        p.SetState(p.FindState('CrouchWalk'),true);
        Check(p,CaelumMotionFrames.CROUCHWALK);
        p.SetState(p.FindState('CrouchIdle'),true);
        Check(p,CaelumDomingoPilotFrames.Start(CaelumDomingoPilotFrames.CROUCH));
        p.SetState(p.FindState('Melee'),true);
        Check(p,CaelumDomingoPilotFrames.Start(CaelumDomingoPilotFrames.MELEE));
        p.SetState(p.FindState('Missile'),true);
        Check(p,CaelumDomingoPilotFrames.Start(CaelumDomingoPilotFrames.MISSILE));
        p.SetState(p.FindState('Pain'),true);
        Check(p,CaelumDomingoPilotFrames.Start(CaelumDomingoPilotFrames.PAIN));
        int life=p.health;
        p.health=0;
        p.SetState(p.FindState('Death'),true);
        Check(p,CaelumDomingoPilotFrames.Start(CaelumDomingoPilotFrames.DEATH));
        p.health=life;
        p.SetState(p.FindState('Raise'),true);
        Check(p,CaelumDomingoPilotFrames.Start(CaelumDomingoPilotFrames.RAISE));
        p.SetState(p.FindState('Spawn'),true);
        int previousType=p.WeaponModel.WeaponType;
        int previousCondition=p.WeaponModel.Durability;
        for(int guard=0;guard<2;guard++)
        {
            if(guard)
            {
                p.WeaponModel.Equipped=true;
                p.WeaponModel.WeaponType=CaelumConstants.WEAPON_TYPE_GIANT_GAUNTLETS;
                p.WeaponModel.Durability=1;
                p.CombatBlockModeActive=true;p.VisualWeaponKey=0;
                Check(p,CaelumPlayerMotion.Cycle(CaelumDomingoPilotFrames.GUARDIDLEBREATHING));
                p.SetState(p.FindState('See'),true);
                Check(p,CaelumPlayerMotion.Cycle(CaelumDomingoPilotFrames.GUARDWALK));
                p.SetState(p.FindState('Run'),true);
                Check(p,CaelumPlayerMotion.Cycle(CaelumDomingoPilotFrames.GUARDRUN));
                p.SetState(p.FindState('Spawn'),true);
            }
            p.VisualLaunch=level.time+1;
            p.Vel.Z=1;
            CaelumPlayerMotion.ObserveGround(p);
            Check(p,CaelumDomingoPilotFrames.Start(guard?CaelumDomingoPilotFrames.GUARDJUMPPREPARE:CaelumDomingoPilotFrames.JUMPPREPARE));
            p.VisualLaunch-=CaelumDomingoPilotFrames.Duration(CaelumDomingoPilotFrames.JUMPPREPARE);
            Check(p,CaelumDomingoPilotFrames.Start(guard?CaelumDomingoPilotFrames.GUARDJUMPAIR:CaelumDomingoPilotFrames.JUMPAIR));
            p.Vel.Z=0;
            CaelumPlayerMotion.ObserveGround(p);
            Check(p,CaelumDomingoPilotFrames.Start(guard?CaelumDomingoPilotFrames.GUARDLANDING:CaelumDomingoPilotFrames.LANDING));
            p.VisualLanding=0;
        }
        p.CombatBlockModeActive=false;p.WeaponModel.Equipped=false;
        p.WeaponModel.WeaponType=previousType;
        p.WeaponModel.Durability=previousCondition;
        p.VisualWeaponKey=0;
        let rest=CaelumRestState.Get(p,true);
        rest.Status=CaelumRestRules.STATUS_ACTIVE;rest.OriginMap=level.MapName;
        for(int mode=0;mode<=1;mode++)
        {
            rest.Mode=mode?CaelumRestRules.MODE_SLEEP:CaelumRestRules.MODE_WAIT;
            if(mode)p.SetState(p.FindState('RestLying'),true);
            else p.SetState(p.FindState('RestSeated'),true);
            rest.MotionPhase=CaelumRestMotionData.NONE;
            Check(p,CaelumPlayerMotion.Cycle(mode?CaelumDomingoPilotFrames.SLEEPING:CaelumDomingoPilotFrames.SEATED));
            for(int phase=1;phase<=6;phase++)
            {
                if(phase<5 && (phase>2)!=bool(mode))continue;
                rest.MotionPhase=phase;
                int duration=CaelumRestMotionData.Duration(phase);
                for(int age=0;age<duration;age++)
                {
                    rest.MotionStarted=level.time-age;
                    int index=CaelumRestMotionData.StateIndex(phase,age,bool(mode));
                    int expected=CaelumRestMotionData.NativeFrame(index);
                    if(phase==5)expected+=CaelumMotionFrames.EATING;
                    if(phase==6)expected+=CaelumMotionFrames.DRINKING;
                    Check(p,expected);
                }
            }
        }
        rest.Status=CaelumRestRules.STATUS_NONE;rest.MotionPhase=0;
        p.SetState(p.FindState('Spawn'),true);
        p.UpdateWorldCarbineVisual();
        Console.Printf("SCREENING dispatch complete");
    }
}
