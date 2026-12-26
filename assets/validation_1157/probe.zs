class CA1157Probe : EventHandler
{
    CaelumCombatActor cast[4];
    int started,checks,errors,blocked;
    override void ConsoleProcess(ConsoleEvent e)
    {
        if(e.Name=='qa_close')while(Menu.GetCurrentMenu()!=null)Menu.GetCurrentMenu().Close();
    }

    void Check(bool ok,String label)
    {
        checks++;
        if(!ok){errors++;Console.Printf("PROBE FAIL %s at %d",label,level.time-started);}
    }

    void Shoot(CaelumPlayer u)
    {
        u.EffectiveEvasionChance=100;
        u.DamageMobj(u,u,1,'Hitscan',DMG_NO_ARMOR,u.Angle);
    }

    override void NetworkProcess(ConsoleEvent e)
    {
        let u=CaelumPlayer(players[0].mo);
        if(u==null)return;
        if(e.Name=='qa_start')
        {
            u.CharacterCreationComplete=true;
            u.CreationWizardOpen=false;
            u.bNotarget=true;
            u.CurrentHunger=u.CurrentThirst=u.CurrentSleep=u.CurrentLucidity=100;
            u.PersistCharacterState();
            u.SetOrigin((280,0,0),false);
            u.Angle=180;
            let hud=CaelumHUDOverlay(EventHandler.Find("CaelumHUDOverlay"));
            if(hud!=null)hud.HUDFont=null;
            static const Name species[]={"CaelumRonnie","CaelumGiantRat","CaelumMandinga","CaelumBestiary001"};
            for(int i=0;i<4;i++)
            {
                let npc=CaelumCombatActor(Actor.Spawn(species[i],(0,i*92-138,0),NO_REPLACE));
                cast[i]=npc;
                npc.Angle=0;npc.tics=-1;
            }
        }
        if(e.Name=='qa_hit')
        {
            started=level.time;
            u.bInvulnerable=false;
            u.CombatChannelModeActive=true;
            Shoot(u);
            Check(!u.LastEvasionAttempted && !u.LastEvasionSucceeded && !CaelumEvasion.Active(u),"seal eligibility");
            u.CombatChannelModeActive=true;
            Check(u.LiveEvasionChance()==0,"seal HUD");
            u.CombatChannelModeActive=false;
            u.WeaponModel.WeaponType=CaelumConstants.WEAPON_TYPE_SWORD;
            u.WeaponModel.Equipped=true;u.WeaponModel.Durability=u.WeaponModel.GetMaximumDurability();
            Check(u.BeginPhysicalAttackCycle(false) && u.PhysicalAttackPending,"real sword preparation");
            u.PendingPhysicalCharged=true;u.WeaponChargeActive=true;
            u.EquippedWeaponCooldownRemaining=3;
            u.AttackAnimationDurationTics=48;
            let fists=CaelumUnarmedWeapon(u.FindInventory("CaelumUnarmedWeapon"));
            if(fists!=null)fists.Punching=true;
            Shoot(u);
            Check(u.LastEvasionSucceeded && CaelumAttackGate.Blocked(u),"player dodge");
            Check(!u.PhysicalAttackPending && !u.PendingPhysicalCharged && !u.WeaponChargeActive
                && u.AttackAnimationDurationTics==0 && u.EquippedWeaponCooldownRemaining==0,"windup interrupted");
            Check(fists!=null && !fists.Punching,"punch interrupted");
            u.StaffCastPending=true;u.PendingStaffAnimaCost=10;
            Shoot(u);
            Check(!u.StaffCastPending && u.PendingStaffAnimaCost==0 && u.LastStaffCastInterrupted,"staff interrupted");
            for(int i=0;i<4;i++)
            {
                let npc=cast[i];
                npc.bInvulnerable=false;npc.bDormant=false;
                State attack=i>=2?npc.MissileState:npc.MeleeState;
                if(attack!=null)npc.SetState(attack,true);
                npc.EffectiveCombatEvasionChance=100;
                npc.DamageMobj(u,u,1,'Hitscan',DMG_NO_ARMOR,0);
                Check(npc.LastCombatEvasionSucceeded && CaelumAttackGate.Blocked(npc),String.Format("npc %d rolled",i));
                Check(attack==null || npc.CurState!=attack,String.Format("npc %d interrupt",i));
                npc.target=null;npc.tics=-1;
            }
        }
        if(e.Name=='qa_end')
        {
            Check(blocked==14,"exactly 14 tics");
            u.EffectiveEvasionChance=0;
            u.DamageMobj(u,u,1,'Hitscan',DMG_NO_ARMOR,u.Angle);
            Check(u.LastEvasionAttempted && !u.LastEvasionSucceeded && !CaelumEvasion.Active(u),"failed roll");
            u.EffectiveEvasionChance=100;
            u.DamageMobj(u,u,1,'Hitscan',DMG_NO_ARMOR|DMG_EXPLOSION,u.Angle);
            Check(!u.LastEvasionAttempted && !CaelumEvasion.Active(u),"explosion");
            for(int i=0;i<4;i++)Check(cast[i].Evasion==null && cast[i].Roll==0 && cast[i].WorldOffset==(0,0,0),"restore");
            Console.Printf("PROBE %s %d checks, %d active tics",errors?"FAIL":"PASS",checks,blocked);
        }
    }

    override void WorldTick()
    {
        if(!started)return;
        int tic=level.time-started;
        let u=CaelumPlayer(players[0].mo);
        if(tic<0 || tic>15)return;
        bool active=tic<14;
        if(CaelumAttackGate.Blocked(u))blocked++;
        Check(CaelumAttackGate.Blocked(u)==active,"player deadline");
        Check((CaelumPlayerActionMotion.Sample(u)/5==CaelumPlayerActionMotion.EVADE)==active,"player gesture");
        for(int i=0;i<4;i++)
        {
            Check(CaelumAttackGate.Blocked(cast[i])==active,"npc deadline");
            if(tic==7)Check(cast[i].Roll!=0 && cast[i].WorldOffset!=(0,0,0),"npc sidestep");
        }
        if(tic==13)Check(!u.BeginPhysicalAttackCycle(false) && !u.PhysicalAttackPending,"late attack rejected");
        if(tic==14)Check(u.BeginPhysicalAttackCycle(false) && u.PhysicalAttackPending,"new sword preparation");
        if(tic==13 || tic==14)
        {
            if(tic==14)Check(u.EvasionHeldButtons==CaelumEvasion.INPUT,"held across PlayerThink");
            int original=u.player.cmd.buttons;
            u.player.cmd.buttons=BT_ATTACK|BT_ALTATTACK|BT_JUMP;
            CaelumEvasion.FilterInput(u);
            Check(u.player.cmd.buttons==BT_JUMP,"held buttons");
            if(tic==14)
            {
                u.player.cmd.buttons=BT_ALTATTACK;CaelumEvasion.FilterInput(u);
                u.player.cmd.buttons=BT_ATTACK|BT_ALTATTACK;CaelumEvasion.FilterInput(u);
                Check(u.player.cmd.buttons==BT_ATTACK,"fresh press");
            }
            u.player.cmd.buttons=original;
        }
    }
}
