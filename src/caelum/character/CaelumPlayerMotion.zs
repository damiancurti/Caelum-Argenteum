// #1054. El reloj visual observa la simulación. Nunca encola una orden,
// modifica la velocidad ni consume recursos del personaje.
class CaelumPlayerMotion : Object play
{
    static void ObserveGround(CaelumPlayer body)
    {
        if(!body.player || (body.player.cheats&CF_PREDICTING))return;
        if(body.health<=0 || body.WaterLevel>0 || body.bNoGravity || CaelumRestState.IsActive(body)
            || CaelumTelekinesisRules.Held(body) || body.CreationWizardOpen)
        {
            body.VisualAirborne=false;body.VisualLanding=0;body.VisualLaunch=0;
            return;
        }
        bool flying=!body.bOnMobj && (body.Pos.Z>body.FloorZ || body.Vel.Z>0);
        if(flying)body.VisualLanding=0;
        else if(body.VisualAirborne){body.VisualLanding=level.time+1;body.VisualLaunch=0;}
        body.VisualAirborne=flying;
    }

    static int BankSprite(int motion)
    {
        let registry=GetDefaultByType("CaelumMotionFrames");
        return registry.FindStateByString(String.Format("Bank%d",motion/26)).sprite;
    }

    static int RestFrame(int phase,int age,bool sleeping)
    {
        int index=CaelumRestMotionData.StateIndex(phase,age,sleeping);
        if(index<0)return -1;
        int frame=CaelumRestMotionData.NativeFrame(index);
        if(phase==CaelumRestMotionData.EAT)return CaelumMotionFrames.EATING+frame;
        if(phase==CaelumRestMotionData.DRINK)return CaelumMotionFrames.DRINKING+frame;
        return frame;
    }

    static int Cycle(int clip)
    {
        return CaelumDomingoPilotFrames.FrameFor(clip,level.time%CaelumDomingoPilotFrames.Duration(clip));
    }

    static int Sample(CaelumPlayer body,int pose)
    {
        if(!body.CharacterCreationComplete || body.CreationWizardOpen)return -1;
        int frame=body.CurState.Frame;
        int age=Max(0,body.CurState.Tics-body.tics);
        if(pose>=12 && pose<=15)
        {
            // Los dos estados usan los mismos dibujos en orden inverso.
            bool dying=body.health<=0;
            int clip=dying?CaelumDomingoPilotFrames.DEATH:CaelumDomingoPilotFrames.RAISE;
            if(body.tics<0)return CaelumDomingoPilotFrames.Start(clip)+CaelumDomingoPilotFrames.Count(clip)-1;
            return CaelumDomingoPilotFrames.FrameFor(clip,(dying?frame-18:25-frame)*body.CurState.Tics+age);
        }
        if(pose==16 || pose==17)
        {
            if(CaelumRestState.MotionLocked(body))
            {
                let rest=CaelumRestState.Get(body);
                return RestFrame(rest.MotionPhase,Max(0,level.time-rest.MotionStarted),rest.Mode==CaelumRestRules.MODE_SLEEP);
            }
            return Cycle(pose==16?CaelumDomingoPilotFrames.SEATED:CaelumDomingoPilotFrames.SLEEPING);
        }
        if(pose==11)
            return CaelumDomingoPilotFrames.FrameFor(CaelumDomingoPilotFrames.PAIN,
                age+(body.CurState==body.FindState("Pain")?0:body.CurState.Tics));
        if(pose==9 || pose==10 || pose==31 || pose==32)
        {
            bool melee=frame>=10;
            return CaelumDomingoPilotFrames.FrameFor(melee?CaelumDomingoPilotFrames.MELEE:CaelumDomingoPilotFrames.MISSILE,
                (frame-(melee?10:2))*body.CurState.Tics+age);
        }
        bool guard=body.CombatBlockModeActive && body.HasActiveBlockSource();
        if(body.VisualAirborne)
        {
            int elapsed=level.time+1-body.VisualLaunch;
            if(body.VisualLaunch>0 && elapsed>=0 && elapsed<CaelumDomingoPilotFrames.Duration(CaelumDomingoPilotFrames.JUMPPREPARE))
                return CaelumDomingoPilotFrames.FrameFor(guard?CaelumDomingoPilotFrames.GUARDJUMPPREPARE:CaelumDomingoPilotFrames.JUMPPREPARE,elapsed);
            return CaelumDomingoPilotFrames.Start(guard?CaelumDomingoPilotFrames.GUARDJUMPAIR:CaelumDomingoPilotFrames.JUMPAIR);
        }
        int landed=level.time+1-body.VisualLanding;
        if(body.VisualLanding>0 && landed>=0 && landed<CaelumDomingoPilotFrames.Duration(CaelumDomingoPilotFrames.LANDING))
            return CaelumDomingoPilotFrames.FrameFor(guard?CaelumDomingoPilotFrames.GUARDLANDING:CaelumDomingoPilotFrames.LANDING,landed);
        if(pose==6 || (pose>=26 && pose<=28))return CaelumDomingoPilotFrames.Start(CaelumDomingoPilotFrames.CROUCH);
        if(pose==7 || pose==8)
        {
            int span=Max(1,body.CurState.Tics);
            int step=(frame-3)*span+age;
            int count=CaelumMotionFrames.COUNT-CaelumMotionFrames.CROUCHWALK;
            return CaelumMotionFrames.CROUCHWALK+Clamp(step*count/(4*span),0,count-1);
        }
        if(pose==21 || pose==24)return CaelumDomingoPilotFrames.FrameFor(CaelumDomingoPilotFrames.MISSILE,
            Max(0,CaelumDomingoPilotFrames.Duration(CaelumDomingoPilotFrames.MISSILE)-(body.WorldCarbineShotUntil-level.time)));
        if(pose==4 || pose==5 || pose==29 || pose==30)
            return Cycle(guard?CaelumDomingoPilotFrames.GUARDRUN:CaelumDomingoPilotFrames.RUN);
        if(pose==2 || pose==3 || pose==19 || pose==20 || (pose==23 && body.Vel.XY.Length()>0.01))
            return Cycle(guard?CaelumDomingoPilotFrames.GUARDWALK:CaelumDomingoPilotFrames.WALK);
        return Cycle(guard?CaelumDomingoPilotFrames.GUARDIDLEBREATHING:CaelumDomingoPilotFrames.IDLEBREATHING);
    }
}
