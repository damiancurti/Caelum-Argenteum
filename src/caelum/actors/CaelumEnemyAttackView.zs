// Sólo presentación: el estado conserva su acción, su duración, su RNG y sus índices guardados.
class CaelumEnemyAttackView : Actor
{
    static int Phase(int remaining, int duration)
    {
        return Clamp(4*(duration-Max(0,remaining))/Max(1,duration),0,3);
    }

    static int WeaponSample(CaelumCombatActor body, State prepare)
    {
        if(prepare==null || prepare.Tics<=0 || prepare.NextState==null)return -1;
        if(body.CurState==prepare)return Phase(body.Tics,body.WeaponCyclePreparationTics);
        if(body.CurState==prepare.NextState.NextState)
            return 4+Phase(body.Tics,int(Ceil(body.WeaponCycleTics))-body.WeaponCyclePreparationTics);
        return -1;
    }

    static void Bestiary(CaelumMandinga body)
    {
        if(body.CurState==null || body.health<=0)return;
        int sample=WeaponSample(body,body.MeleeState);
        if(sample>=0){body.Sprite=body.GetSpriteIndex("BAMT");body.Frame=sample;return;}
        sample=WeaponSample(body,body.MissileState);
        if(sample>=0){body.Sprite=body.GetSpriteIndex("BACT");body.Frame=sample;}
    }

    static void Bite(CaelumGiantRat body)
    {
        State wind=body.MeleeState;
        if(wind==null || wind.Tics<=0 || wind.NextState==null || body.CurState==null)return;
        bool recovering=body.CurState==wind.NextState.NextState;
        if(body.CurState!=wind && !recovering)return;
        int remaining=int(Ceil(body.Tics*CaelumThermalEffects.Speed(body)));
        body.Sprite=body.GetSpriteIndex("RABT");
        body.Frame=(recovering?4:0)+Phase(remaining,body.CurState.Tics);
    }

    static int FixedSample(CaelumCombatActor body,State prepare)
    {
        if(prepare==null || prepare.Tics<=0 || prepare.NextState==null)return -1;
        if(body.CurState==prepare)return Phase(body.Tics,prepare.Tics);
        if(body.CurState==prepare.NextState.NextState)return 4+Phase(body.Tics,body.CurState.Tics);
        return -1;
    }

    static int ToolSample(CaelumResidentTools tools)
    {
        if(tools==null || tools.Phase==CaelumResidentTools.IDLE)return -1;
        if(tools.Phase==CaelumResidentTools.MELEE_CYCLE && tools.ActiveItem!=null)
        {
            double impact=CaelumAttackRules.IsThrust(tools.ActiveItem.ItemType,tools.Secondary)
                ?CaelumAttackRules.THRUST_IMPACT:CaelumAttackRules.SWING_IMPACT;
            return tools.StrikeResolved?4+Clamp(int(4*(tools.CycleProgress-impact)/(1-impact)),0,3)
                :Clamp(int(4*tools.CycleProgress/impact),0,3);
        }
        if(tools.Phase==CaelumResidentTools.RECOVERY)return 6;
        if(tools.Phase==CaelumResidentTools.ICE_EMISSION)return 4;
        return 2;
    }

    static int LoadoutSample(CaelumCompanionLoadout loadout)
    {
        if(loadout==null)return -1;
        int sample=ToolSample(loadout.Tools);
        if(sample<0 && loadout.Magic!=null)sample=loadout.Magic.PresentationSample();
        return sample;
    }

    static void Resident(CaelumAnchoredResident body)
    {
        if(body.CurState==null || body.health<=0 || body.InStateSequence(body.CurState,body.FindState("Pain")))return;
        int sample=FixedSample(body,body.MeleeState);
        if(sample<0)sample=FixedSample(body,body.MissileState);
        let loadout=body.Companion!=null?body.Companion.Loadout:null;
        if(sample<0 && body.CurState==body.FindState("ResidentToolUse"))
        {
            sample=ToolSample(body.ResidentTools);
        }
        if(sample<0)sample=LoadoutSample(loadout);
        if(sample>=0)
        {
            static const int pose[]={0,2,3,3,4,4,3,0};
            if(body.MeleeState!=null)body.Sprite=body.MeleeState.Sprite;
            body.Frame=pose[sample];
        }
    }

    States
    {
    Spawn:
        BAMT ABCDEFGH 1;
        BACT ABCDEFGH 1;
        RABT ABCDEFGH 1;
        Stop;
    }
}
