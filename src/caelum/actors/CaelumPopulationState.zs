// #128: población derivada del mapa, independiente de la cámara y de TACTORS.
class CaelumSharedMarch : Object play
{
    Array<double> PointX,PointY,PointZ;
    void Append(vector3 p){PointX.Push(p.X);PointY.Push(p.Y);PointZ.Push(p.Z);}
    vector3 ReadPoint(int n){return (PointX[n],PointY[n],PointZ[n]);}
}

// #1143: las altas del mismo tic comparten un único saldo. El censo de IA
// sigue siendo una instantánea estable hasta el siguiente WorldTick.
class CaelumSiegeSlots : Object play
{
    int Raiders,Guards,Outside;

    void Reset(int others=0){Raiders=0;Guards=0;Outside=others;}

    int Available(bool attacking)
    {
        int seats=Max(0,CaelumConstants.SIEGE_COMBATANT_LIMIT-Outside);
        // Misma proporción del ensayo #1141 sobre las plazas libres de jugadores.
        int raiderLimit=int(Round(seats*CaelumConstants.SIEGE_ATTACKER_SHARE));
        int side=attacking ? raiderLimit-Raiders : seats-raiderLimit-Guards;
        return Max(0,Min(side,seats-Raiders-Guards));
    }
}

class CaelumPopulationState : Object play
{
    int Revision, LivingCombatants;
    // Estado derivado del mapa. Nunca se serializa ni se consulta desde otra partida.
    transient CaelumThermalWorld ClimateWorld;
    transient CaelumSiegeSlots SiegeSlots;
    transient int HeightTic;
    transient double HeightZ, HeightValue;
    transient bool HeightValid;
    transient Array<CaelumSharedMarch> Marches;
    int NextMaintenancePhase;
    bool HighDensity;
    double PerceptionMaximumHeight,PerceptionMaximumInsightFactor;
    Array<CaelumSiegeCombatant> UnlinkedGuards;

    static CaelumPopulationState Get()
    {
        let owner=CaelumMassAIScheduler(EventHandler.Find("CaelumMassAIScheduler"));
        return owner!=null ? owner.Population : null;
    }

    void IncludeHearing(CaelumCombatActor body)
    {
        if(body!=null && body.health>0)PerceptionMaximumInsightFactor=Max(PerceptionMaximumInsightFactor,CaelumVisualPerception.InsightFactor(body));
    }

    void Refresh()
    {
        // Reconstrucción idempotente: también detecta resurrecciones y cambios
        // de flags. El resultado permanece estable durante este tic completo.
        LivingCombatants=0;UnlinkedGuards.Clear();
        bool portMap=level.MapName=="MAP03";
        if(portMap && SiegeSlots==null)SiegeSlots=new("CaelumSiegeSlots");
        if(SiegeSlots!=null)SiegeSlots.Reset();
        PerceptionMaximumHeight=CaelumPerceptionData.REFERENCE_VISIBLE_HEIGHT;
        PerceptionMaximumInsightFactor=1;
        let it=ThinkerIterator.Create("CaelumCombatActor");
        CaelumCombatActor body;
        while((body=CaelumCombatActor(it.Next()))!=null)
        {
            // Reutilizar el censo autorizado: enlazar cambios de mapa sin otro recorrido.
            if(body.MaintenancePopulation!=self)
            {
                body.ResetMaintenanceForTravel();
                body.MaintenancePopulation=self;
            }
            if(body.health<=0)continue;
            if(body.bShootable){LivingCombatants++;PerceptionMaximumHeight=Max(PerceptionMaximumHeight,body.Height);PerceptionMaximumInsightFactor=Max(PerceptionMaximumInsightFactor,CaelumVisualPerception.InsightFactor(body));}
            if(portMap && body.bShootable)
            {
                if(body.SiegeCombatant!=null && body.SiegeCombatant.Encounter is "CaelumPortSiege")
                    SiegeSlots.Raiders++;
                else
                {
                    let guard=CaelumPortDefender(body);
                    if(guard!=null && guard.Port!=null)SiegeSlots.Guards++;
                }
            }
            if(body.bNoBlockmap && body.SiegeCombatant!=null)
                UnlinkedGuards.Push(body.SiegeCombatant);
        }
        for(int p=0;p<MAXPLAYERS;p++)
            if(playeringame[p] && players[p].mo!=null && players[p].mo.health>0
                && players[p].mo.bShootable){LivingCombatants++;PerceptionMaximumHeight=Max(PerceptionMaximumHeight,players[p].mo.Height);}
        if(portMap)SiegeSlots.Outside=LivingCombatants-SiegeSlots.Raiders-SiegeSlots.Guards;
        HighDensity=LivingCombatants>=CaelumConstants.HIGH_DENSITY_COMBATANTS;
        ClimateWorld=HighDensity ? CaelumThermalWorld.Get() : null;
        HeightValid=false;
        for(int slot=0;slot<MAXPLAYERS;slot++)
        {
            if(!playeringame[slot])continue;
            let user=CaelumPlayer(players[slot].mo);
            if(user!=null)user.CaCityDetail=HighDensity && CaelumBarracasData.IsCurrent() ? 1 : 0;
        }
        Revision=1;
    }
}
