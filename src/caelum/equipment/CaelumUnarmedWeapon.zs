// Respaldo nativo propio. Conserva alcance, daño y cadencia de los puños
// anteriores; no importa imágenes, puffs visibles ni sonidos de Doom.
class CaelumUnarmedWeapon : Weapon
{
    const WINDUP_TICS=4;
    const RECOVERY_TICS=5;
    static int RollDamage(bool strong){return Random[Punch](1,10)*2*(strong?10:1);}
    static double DirectionOffset(){return Random2[Punch]()*(5.625/256);}
    int PunchFrame;
    bool Punching;
    bool LeftPunch;
    transient CaelumFirstPersonShield ShieldView;

    Default
    {
        Weapon.SelectionOrder 3700;
        Weapon.SlotNumber 1;
        Weapon.KickBack 100;
        Tag "$CA_UNARMED_NAME";
        +WEAPON.WIMPY_WEAPON +WEAPON.MELEEWEAPON +WEAPON.NOAUTOSWITCHTO
        +INVENTORY.UNDROPPABLE +WEAPON.NOALERT
    }

    action void A_CaelumFistStart()
    {
        let user=CaelumPlayer(invoker.Owner);
        if(user==null || !user.CharacterCreationComplete || user.CreationWizardOpen
            || user.EquipmentMenuOpen || user.CraftingMenuOpen || user.IsPhysicallyImmobilized()
            || CaelumClassCastView.Active(user) || CaelumAttackGate.Blocked(user))return;
        invoker.Punching=false;
        if (user.DerivedStats==null) return;
        double cost=CaelumAttackRules.NaturalAir()*user.DerivedStats.AirConsumptionMultiplier;
        if (!CaelumAirPayment.CanAfford(user,cost)) return;
        CaelumAirPayment.Spend(user,cost);
        CaelumNoise.Emit(user,CaelumNoiseData.SWING);
        user.UpdateAirStateEffects();
        invoker.Punching=true; invoker.PunchFrame=0;
        invoker.LeftPunch=!invoker.LeftPunch;
    }

    action void A_CaelumFistImpact()
    {
        if(!invoker.Punching)return;
        let user=CaelumPlayer(invoker.Owner);
        if(user==null || user.health<=0 || user.IsPhysicallyImmobilized()
            || CaelumClassCastView.Active(user) || CaelumAttackGate.Blocked(user))return;
        int damage=RollDamage(user.FindInventory("PowerStrength")!=null);
        double direction=user.Angle+DirectionOffset();
        double distance=user.MeleeRange+MELEEDELTA;
        double aim=user.AimLineAttack(direction,distance,null,0,ALF_CHECK3D);
        FTranslatedLineTarget hit;
        user.LineAttack(direction,distance,aim,damage,'Melee',"CaelumSilentDetectionPuff",LAF_ISMELEEATTACK,hit);
        if(hit.linetarget!=null)CaelumNoise.Emit(user,CaelumNoiseData.IMPACT);
        if(hit.linetarget!=null)
        {
            user.Angle=hit.angleFromSource;
        }
    }

    override void PSpriteTick(PSprite baseView)
    {
        Super.PSpriteTick(baseView);
        if(baseView.ID!=PSP_WEAPON)return;
        let user=CaelumPlayer(Owner);
        if(user==null || user.player==null)return;
        if(user.player.ReadyWeapon!=self || user.health<=0 || !user.CharacterCreationComplete
            || user.CreationWizardOpen || user.EquipmentMenuOpen || user.CraftingMenuOpen
            || CaelumRestState.IsActive(user) || user.ForcedSleepTics>0)
        {CaelumFirstPersonLayers.Clear(user);CaelumFirstPersonShield.Clear(user);ShieldView=null;return;}
        user.A_ClearOverlays(10,40);
        user.A_ClearOverlays(46,50);
        user.A_ClearOverlays(53,53);
        if(ShieldView==null)ShieldView=new("CaelumFirstPersonShield");
        bool outgoing=user.player.PendingWeapon!=null && user.player.PendingWeapon!=WP_NOCHANGE
            && user.player.PendingWeapon!=self;
        bool shieldBlocking=ShieldView.Update(user,baseView,outgoing,Punching);
        if(shieldBlocking)
        {
            CaelumFirstPersonLayers.Clear(user);
            if(Punching && ++PunchFrame>=22)Punching=false;
            return;
        }
        double lower=Max(0.0,baseView.y-WEAPONTOP);
        vector2 root=(baseView.x-lower*0.85,lower);
        double pulse=Punching?Sin(Clamp(PunchFrame,0,21)*180.0/22):0;
        // Antebrazos del mismo conjunto que las armas, unidos al borde inferior.
        vector2 left=(108,163),right=(212,163);
        if(LeftPunch)left+=(pulse*38,-pulse*25);
        else right+=(-pulse*38,-pulse*25);
        // La mano que ya sujeta el escudo sustituye al puño izquierdo libre.
        if(user.player.FindPSprite(CaelumFirstPersonShield.BODY_LAYER)!=null)
            user.A_ClearOverlays(51,51);
        else CaelumFirstPersonLayers.Hand(user,51,9,left+root,(0,0),0.90,0);
        CaelumFirstPersonLayers.Hand(user,52,10,right+root,(0,0),0.90,0);
        CaelumClassCastView.Apply(user);
        if(Punching && ++PunchFrame>=22)Punching=false;
    }

    action void A_CaelumTarotInput()
    {
        let user = CaelumPlayer(invoker.Owner);
        if (user != null) user.ReserveTarotInput();
    }

    action void A_CaelumClassInput()
    {
        let user=CaelumPlayer(invoker.Owner);
        if(user!=null)user.ReserveClassAbilityInput();
    }

    action void A_CaelumRacialInput()
    {
        let user=CaelumPlayer(invoker.Owner);
        if(user!=null)user.ReserveRacialAbilityInput();
    }

    action void A_CaelumChannelInput()
    {
        let user=CaelumPlayer(invoker.Owner);
        if(user!=null)user.RequestCombatChannelInput();
    }

    action void A_CaelumReady()
    {
        int flags=WRF_ALLOWUSER1|WRF_ALLOWUSER2|WRF_ALLOWUSER3|WRF_ALLOWUSER4;
        if(CaelumClassCastView.Active(CaelumPlayer(invoker.Owner)))
            flags|=WRF_NOSWITCH|WRF_NOFIRE;
        A_WeaponReady(flags);
    }

    States
    {
    Ready:
        TNT1 A 1 A_CaelumReady;
        Loop;
    Select:
        TNT1 A 1 A_Raise;
        Loop;
    Deselect:
        TNT1 A 1 A_Lower;
        Loop;
    Fire:
        TNT1 A 0 A_CaelumFistStart;
        TNT1 A WINDUP_TICS;
        TNT1 A WINDUP_TICS A_CaelumFistImpact;
        TNT1 A RECOVERY_TICS;
        TNT1 A WINDUP_TICS;
        TNT1 A RECOVERY_TICS A_ReFire;
        Goto Ready;
    User3:
        TNT1 A 0 A_CaelumTarotInput;
        TNT1 A 1;
        Goto Ready;
    Spawn:
        TNT1 A -1;
        Stop;
    // Anexar controles nuevos sin desplazar estados de saves anteriores.
    User1:
        TNT1 A 0 A_CaelumRacialInput;
        TNT1 A 1;
        Goto Ready;
    User4:
        TNT1 A 0 A_CaelumClassInput;
        TNT1 A 1;
        Goto Ready;
    User2:
        TNT1 A 0 A_CaelumChannelInput;
        TNT1 A 1;
        Goto Ready;
    }
}
