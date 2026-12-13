    // Sólo en la copia descartable, después de la última marca, sin guardado.
    void CheckGroups()
    {
        let port=CaelumPortSiege.Get();
        if(port==null || !port.HighDensity){Console.Printf("CHECK42 density");return;}
        int tested=0,flankReplacements=0,hidden=0,nearby=0,geometry=0;
        for(int i=0;i<port.FormationGroups.Size();i++)
        {
            let f=port.FormationGroups[i];
            if(f.Leader==null || f.Leader.Body==null || f.Members.Size()<4)continue;
            let leader=f.Leader.Body.SiegeCombatant;
            let group=leader.GroupCandidates;
            if(group==null)continue;
            group.AssignFlanks(leader);
            let a=group.LeftScout;let b=group.RightScout;
            if(a==null || b==null || a==b || a==leader || b==leader)
            {Console.Printf("CHECK42 missing flank %d",i);return;}
            int observers=0;
            for(int j=0;j<f.Members.Size();j++)
            {
                let member=f.Members[j];let entry=member.Body.SiegeCombatant;
                if(group.Observes(entry,leader))observers++;
                if(!group.Available(entry,leader))continue;
                if(member.Offset.Y>a.Body.Formation.Offset.Y || member.Offset.Y<b.Body.Formation.Offset.Y)
                {Console.Printf("CHECK42 wrong side");return;}
            }
            if(observers!=3){Console.Printf("CHECK42 observer count %d",observers);return;}
            int prior=a.Body.ForcedSleepTics;
            a.Body.ForcedSleepTics=TICRATE;
            group.ScoutCheckTic=level.time-1;
            if(group.Observes(a,leader) || group.LeftScout==null || group.RightScout==null)
            {Console.Printf("CHECK42 sleeping scout");return;}
            a.Body.ForcedSleepTics=prior;
            group.AssignFlanks(leader);
            b.CommandLeader=null;
            group.ScoutCheckTic=level.time-1;
            if(group.Observes(b,leader)){Console.Printf("CHECK42 detached scout");return;}
            b.CommandLeader=leader;group.AssignFlanks(leader);
            flankReplacements++;
            vector3 route=f.RoutePoint(f.Spacing);
            f.CommandOwner=null;
            vector3 plain=f.RoutePoint(f.Spacing);
            f.CommandOwner=port;
            if((plain-route).Length()>0.000001){Console.Printf("CHECK42 route");return;}
            tested++;
            if(nearby!=0)continue;
            let body=leader.Body;
            CaelumPortDefender guard;
            for(int k=0;k<port.Defenders.Size();k++)
            {
                let candidate=port.Defenders[k];
                if(CaelumVisualPerception.Opponent(body,candidate) && !CaelumVisualPerception.CanSee(body,candidate)
                    && candidate.CombatArmor!=null){guard=candidate;break;}
            }
            if(guard==null){Console.Printf("CHECK42 no eligible guard %d %d",i,port.Defenders.Size());continue;}
            let evidence=CaelumVisualPerception.Evidence(body);
            if(CaelumVisualPerception.Acquire(body,guard,false)==guard)
            {Console.Printf("CHECK42 hidden target");return;}
            hidden++;
            vector3 old=guard.Pos;
            guard.SetOrigin(body.Pos,false);
            evidence.Damaged(body,guard);
            if(evidence.SiegeWork==null || !evidence.SiegeWork.Urgent || !evidence.VisibleNow
                || CaelumSiegeWork.Sample(body,null,leader,null)!=guard || group.Spot!=guard)
            {Console.Printf("CHECK42 damage or contact");return;}
            guard.SetOrigin(old,false);
            if(CaelumSiegeWork.Sample(body,null,leader,guard)==guard)
            {Console.Printf("CHECK42 lost sight");return;}
            nearby++;
            let cache=guard.GetActorMaintenance();
            guard.UpdateCombatHealthEffects();guard.UpdateActorOffensiveStatistics();
            int original=guard.CombatArmor.Durability[0];
            guard.CombatArmor.Durability[0]=original+1;
            if(!cache.OffenseChanged(guard,false) || cache.HealthReady)
            {Console.Printf("CHECK42 offense invalidation");return;}
            guard.UpdateActorOffensiveStatistics();guard.UpdateCombatHealthEffects();
            guard.CombatArmor.Durability[0]=original;
            if(!cache.HealthChanged(guard) || cache.OffenseReady)
            {Console.Printf("CHECK42 health invalidation");return;}
            guard.UpdateCombatHealthEffects();guard.UpdateActorOffensiveStatistics(true);
        }
        let pairs=ThinkerIterator.Create("CaelumContaminationContact");
        CaelumContaminationContact pair;
        while((pair=CaelumContaminationContact(pairs.Next()))!=null)
        {
            if(!pair.StableParts())continue;
            if(!pair.Touching()){Console.Printf("CHECK42 contact overlap");return;}
            bool solid=pair.First.bSolid;
            pair.First.bSolid=false;
            if(pair.StableParts()){Console.Printf("CHECK42 solidity");return;}
            pair.First.bSolid=solid;
            geometry++;break;
        }
        if(tested==0 || hidden==0 || nearby==0 || geometry==0)
        {Console.Printf("CHECK42 incomplete %d %d %d %d",tested,hidden,nearby,geometry);return;}
        Console.Printf("CHECK42 PASS groups=%d replacements=%d unseen=%d damage=%d parts=%d",tested,flankReplacements,hidden,nearby,geometry);
    }
