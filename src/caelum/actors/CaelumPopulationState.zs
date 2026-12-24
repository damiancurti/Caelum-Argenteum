// #128: población derivada del mapa, independiente de la cámara y de TACTORS.
class CaelumSharedMarch : Object play
{
    Array<double> PointX,PointY,PointZ;
    void Append(vector3 p){PointX.Push(p.X);PointY.Push(p.Y);PointZ.Push(p.Z);}
    vector3 ReadPoint(int n){return (PointX[n],PointY[n],PointZ[n]);}
}

class CaelumPopulationState : Object play
{
    int Revision, LivingCombatants;
    // Estado derivado del mapa. Nunca se serializa ni se consulta desde otra partida.
    transient CaelumThermalWorld ClimateWorld;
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
            if(body.bNoBlockmap && body.SiegeCombatant!=null)
                UnlinkedGuards.Push(body.SiegeCombatant);
        }
        for(int p=0;p<MAXPLAYERS;p++)
            if(playeringame[p] && players[p].mo!=null && players[p].mo.health>0
                && players[p].mo.bShootable){LivingCombatants++;PerceptionMaximumHeight=Max(PerceptionMaximumHeight,players[p].mo.Height);}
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
