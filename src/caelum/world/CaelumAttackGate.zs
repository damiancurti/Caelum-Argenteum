// Sólo comparte la prohibición de atacar. Esquivar no aplica el grito de batalla.
class CaelumAttackGate : Object play
{
    static bool Blocked(Actor body)
    {return CaelumEvasion.Active(body) || CaelumBattleCry.Active(body);}

    static void Interrupt(Actor body,bool dodging)
    {
        CaelumUtilityStaff.EndEmission(body);
        let user=CaelumPlayer(body);
        if(user!=null)
        {
            if(user.PhysicalAttackPending)
            {
                user.PhysicalAttackPending=false;
                user.PendingPhysicalCharged=false;
                user.AttackAnimationDurationTics=0;
                if(dodging)user.EquippedWeaponCooldownRemaining=0;
            }
            let fists=CaelumUnarmedWeapon(user.FindInventory("CaelumUnarmedWeapon"));
            if(fists!=null)fists.Punching=false;
            user.CancelWeaponCharge();
            if(user.StaffCastPending)user.CancelPendingStaffCast(true);
            if(user.ClassCastActive && CaelumClassAbilityRules.Offensive(user.ClassCastProfession))CaelumClassAbilityRules.Cancel(user);
            user.StopSealChannel(true,false);
            if(user.RacialAbility is "CaelumTelekinesisEffect")CaelumRacialAbilityRules.Deactivate(user);
            user.BolasPreparedTics=0;user.BolasPreparedItem=0;
            return;
        }
        let npc=CaelumCombatActor(body);if(npc==null)return;
        CaelumDemonService.StopBreath(npc,false);
        let bull=CaelumBull(npc);if(bull!=null && bull.BullChargeActive)bull.StopBullCharge();
        let loadout=npc.Companion==null?null:npc.Companion.Loadout;
        if(loadout!=null && loadout.Magic!=null && loadout.Magic.Pending!=null)loadout.Magic.Cancel();
        let resident=CaelumAnchoredResident(npc);
        if(resident!=null && resident.ResidentTools!=null && resident.ResidentTools.Phase!=CaelumResidentTools.IDLE)
            resident.ResidentTools.Finish();
        if(npc.AttackResourceWaiting
            || (npc.MeleeState!=null && npc.InStateSequence(npc.CurState,npc.MeleeState))
            || (npc.MissileState!=null && npc.InStateSequence(npc.CurState,npc.MissileState)))
        {
            npc.AttackResourceWaiting=false;
            npc.AttackResourceResume=null;
            // Evitar otra acción de IA dentro del mismo DamageMobj.
            State next=npc.target!=null && npc.target.health>0 ? npc.SeeState : npc.SpawnState;
            if(next==null)next=npc.SpawnState;
            if(next!=null)npc.SetState(next,dodging);
        }
    }
}
