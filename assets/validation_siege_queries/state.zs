// Private replay evidence, emitted at the final marker of the unscored check.
String RefName(Actor target)
{
    if(target==null)return "-";
    let npc=CaelumCombatActor(target);
    int identity=npc!=null && npc.SiegeCombatant!=null ? npc.SiegeCombatant.StableIdentity : -1;
    let guard=CaelumPortDefender(target);
    return String.Format("%s/%d/%d/%.9f/%.9f/%.9f",target.GetClassName(),identity,
        guard!=null ? guard.HomeIdentity : -1,target.Pos.X,target.Pos.Y,target.Pos.Z);
}

void Unit(String side,int index,CaelumCombatActor body,CaelumSiegeCombatant entry)
{
    if(body==null){Console.Printf("STATE1010 %s %d empty",side,index);return;}
    Console.Printf("STATE1010 %s %d body %s %d %.9f %.9f %.9f %.9f %d %d %d %s %.9f %.9f %.9f %.9f",
        side,index,RefName(body),body.health,body.Vel.X,body.Vel.Y,body.Vel.Z,body.Angle,body.sprite,
        body.frame,body.tics,RefName(body.target),body.CurrentCombatAir,body.CurrentCombatAnima,
        body.CurrentCombatAdrenaline,body.CurrentCombatLucidity);
    if(entry!=null)
        Console.Printf("STATE1010 %s %d order %d %d %d %d %d %s",side,index,entry.StableIdentity,
            entry.Lane,entry.ConfirmedDead,entry.Withdrawing,entry.Exited,
            RefName(entry.CommandLeader!=null ? entry.CommandLeader.Body : null));
    let altitude=body.AltitudeState;
    if(altitude!=null)Console.Printf("STATE1010 %s %d altitude %.12f %.12f %.12f %.12f",
        side,index,altitude.Ratio,altitude.AdaptedDeficit,altitude.RecoveryFactor,altitude.EffortFactor);
    let evidence=body.VisualEvidence;
    if(evidence!=null)
    {
        Console.Printf("STATE1010 %s %d sight %s %s %d %d %.12f",side,index,RefName(evidence.Subject),
            RefName(evidence.IdentifiedSubject),evidence.VisibleNow,evidence.ContinuousSightTics,evidence.Suspicion);
        let memory=evidence.Memory;
        if(memory!=null)
        {
            Console.Printf("STATE1010 %s %d focus %s %d",side,index,RefName(memory.Focus),memory.Records.Size());
            for(int i=0;i<memory.Records.Size();i++)
            {
                let record=memory.Records[i];if(record==null)continue;
                Console.Printf("STATE1010 %s %d memory %d %s %.9f %.9f %.9f %d %s %d",
                    side,index,i,RefName(record.Subject),record.Position.X,record.Position.Y,record.Position.Z,
                    record.ObservedTic,RefName(record.OrderLeader),record.OrderObservedTic);
            }
        }
    }
    let guard=CaelumPortDefender(body);
    let route=entry!=null && entry.FrontNavigation!=null ? entry.FrontNavigation : guard!=null ? guard.CityNavigation : null;
    if(route!=null)
    {
        Console.Printf("STATE1010 %s %d route %d %d %d",side,index,route.Cursor,route.RetryTic,route.Queued);
        for(int i=0;i<route.PointX.Size();i++)
            Console.Printf("STATE1010 %s %d step %d %.9f %.9f",side,index,i,route.PointX[i],route.PointY[i]);
    }
}

void StateSnapshot()
{
    let port=CaelumPortSiege.Get();if(port==null)return;
    Console.Printf("STATE1010 tic %d",level.time);
    for(int i=0;i<port.Attackers.Size();i++)
    {
        let e=port.Attackers[i];Unit("A",i,e!=null ? e.Body : null,e);
    }
    for(int i=0;i<port.Defenders.Size();i++)
    {
        let body=port.Defenders[i];Unit("D",i,body,body!=null ? body.SiegeCombatant : null);
    }
    for(int i=0;i<port.Machines.Size();i++)
    {
        let machine=port.Machines[i];if(machine!=null)
            Console.Printf("STATE1010 M %d %s %d %d %d",i,RefName(machine),machine.health,machine.frame,machine.tics);
    }
    let contact=ThinkerIterator.Create("CaelumContaminationContact");CaelumContaminationContact pair;
    int count=0;
    while((pair=CaelumContaminationContact(contact.Next()))!=null)
        Console.Printf("STATE1010 pair %d %s %s %d",count++,RefName(pair.First),RefName(pair.Second),pair.LastCollisionTic);
    let carriers=ThinkerIterator.Create("CaelumContaminationCarrier");CaelumContaminationCarrier carrier;
    count=0;
    while((carrier=CaelumContaminationCarrier(carriers.Next()))!=null)
        Console.Printf("STATE1010 dirt %d %s %.14f",count++,RefName(carrier.Owner),carrier.State!=null?carrier.State.Concentration:0);
    Console.Printf("STATE1010 end");
}
