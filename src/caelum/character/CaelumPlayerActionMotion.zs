// Gestos del cuerpo modular. Las fases sólo consultan resultados de juego.
class CaelumPlayerActionMotion : Object play
{
    const INSTINCT=0;
    const REACH=1;
    const RESOLVE=2;
    const TRICK=3;
    const INVOKE=4;
    const RELEASE=5;
    const SEAL=6;
    const TAROT=7;
    const STAGGER=8;
    const EVADE=9;
    const DRAW=10;
    const RELOAD=11;
    const SAMPLES=5;

    static void Begin(CaelumPlayer body,int clip)
    {
        if(body.health<=0)return;
        body.VisualGesture=clip;
        body.VisualGestureStart=level.time;
        body.VisualGestureDuration=clip==EVADE?CaelumEvasion.DURATION:clip==DRAW?20:32;
    }

    // Los cinco apoyos de "evade" en generate_player_action_motion.py.
    static double EvasionBank(double phase)
    {
        static const double angles[]={0.0,-3.6,-9.0,28.0,12.88,0.56,0.0};
        double position=Clamp(phase*SAMPLES+0.5,0.0,5.5);
        int i=int(position);
        double t=position-i;
        return angles[i]+(angles[i+1]-angles[i])*t*t*(3-2*t);
    }

    static void ObserveWeapon(CaelumPlayer body)
    {
        let weapon=body.WeaponModel;
        if(body.health<=0 || body.CharacterProfile==null || !body.CharacterCreationComplete)return;
        int key=weapon!=null && weapon.Equipped?1+weapon.WeaponType*4+Clamp(weapon.Tier,0,3):-1;
        int item=key>0 && weapon.SourceItem!=null?weapon.SourceItem.ItemId:0;
        if(body.VisualWeaponKey!=0 && (body.VisualWeaponKey!=key || body.VisualWeaponItem!=item))Begin(body,DRAW);
        body.VisualWeaponKey=key;body.VisualWeaponItem=item;
    }

    static int Sample(CaelumPlayer body)
    {
        if(body.health<=0 || body.CharacterProfile==null || CaelumRestState.IsActive(body) || body.ForcedSleepTics>0)return -1;
        int clip=-1;
        double phase=0;
        if(CaelumEvasion.Active(body))
        {
            clip=EVADE;
            phase=1.0-double(body.EvasionUntil-level.time)/CaelumEvasion.DURATION;
        }
        else if(body.LucidityPhysicalStunRemaining>0 || body.PainImmobilizationRemaining>0
            || (body.ElementalStatus!=null && body.ElementalStatus.IsLightningStunned()))
        {
            clip=STAGGER;
            phase=0.55+0.23*Sin(level.time*12);
        }
        else if(CaelumClassCastView.Active(body))
        {
            clip=CaelumClassAbilityRules.Offensive(body.ClassCastProfession)?RELEASE:INVOKE;
            phase=1.0-double(body.ClassPreparationTics)/(TICRATE*CaelumClassCastLayout.SECONDS);
        }
        else if(body.CombatChannelModeActive)
        {
            clip=SEAL;
            phase=0.42+0.20*Sin(level.time*8);
        }
        else if(body.RangedReloadActive && body.RangedReloadTotalSeconds>0)
        {
            clip=RELOAD;
            phase=1.0-body.RangedReloadRemainingSeconds/body.RangedReloadTotalSeconds;
        }
        else if(body.VisualGestureDuration>0 && level.time>=body.VisualGestureStart
            && level.time<body.VisualGestureStart+body.VisualGestureDuration)
        {
            clip=body.VisualGesture;
            phase=double(level.time-body.VisualGestureStart)/body.VisualGestureDuration;
        }
        if(clip<0 || clip>RELOAD)return -1;
        return clip*SAMPLES+Clamp(int(phase*SAMPLES),0,SAMPLES-1);
    }

    static int BankSprite(int sample)
    {
        let registry=GetDefaultByType("CaelumPlayerActionFrames");
        return registry.FindStateByString(String.Format("Bank%d",sample/26)).sprite;
    }

    static void Hands(CaelumPlayer body)
    {
        if(body.player==null || body.health<=0 || !body.CharacterCreationComplete
            || body.CreationWizardOpen || body.EquipmentMenuOpen || body.CraftingMenuOpen)return;
        int sample=Sample(body);
        if(sample<0)return;
        int clip=sample/SAMPLES;
        if(clip==INVOKE || clip==RELEASE || clip==RELOAD)return;
        double lift=Sin(180.0*((sample%SAMPLES)+0.5)/SAMPLES);
        if(clip==DRAW || clip==EVADE || clip==STAGGER)
        {
            for(int layer=44;layer<=53;layer++)
            {
                let view=body.player.FindPSprite(layer);
                if(view==null)continue;
                view.x+=clip==EVADE?42*lift:clip==STAGGER?-19*lift:0;
                view.y+=(clip==DRAW?86:22)*lift;
                view.oldx=view.x;view.oldy=view.y;view.bInterpolate=false;
            }
            return;
        }
        body.A_ClearOverlays(10,50);
        body.A_ClearOverlays(53,53);
        double spread=clip==SEAL?42:clip==INSTINCT?50:20;
        CaelumClassCastView.Hand(body,51,true,clip!=TAROT,(114-spread*lift,215-40*lift),-16*lift);
        CaelumClassCastView.Hand(body,52,false,true,(204+(clip==TRICK?-32:12)*lift,213-65*lift),22*lift);
        if(clip==TAROT)
        {
            let card=GetDefaultByType("CaelumPlayerActionFrames").FindState('Card');
            CaelumFirstPersonLayers.Place(body,53,card,(230+12*lift,269-50*lift),(0,0),0.66,-18+23*lift);
            let view=body.player.FindPSprite(53);
            if(view!=null){view.bAddBob=false;view.bInterpolate=false;view.oldx=view.x;view.oldy=view.y;}
        }

    }
}
#include "caelum/character/CaelumPlayerActionFrames.zs"
