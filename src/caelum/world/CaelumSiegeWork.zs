// #1042: un turno regula sólo la enumeración ambiental. La marcha y las
// acciones físicas conservan su reloj y su validación por individuo.
class CaelumSiegeWork : Object play
{
    int Due,LastDelay,Identity;

    int NextTurn(int delay)
    {
        return level.time+1+(Identity%delay-(level.time+1)%delay+delay)%delay;
    }
    bool Urgent;
    Actor Alert;
    CaelumSiegeCombatant Command;

    static void Wake(CaelumCombatActor body,Actor subject)
    {
        if(body==null || body.VisualEvidence==null)return;
        let work=body.VisualEvidence.SiegeWork;
        if(work==null)
        {
            if(body.SiegeCombatant==null && !(body is 'CaelumPortDefender'))return;
            let population=CaelumPopulationState.Get();
            if(population==null || !population.HighDensity)return;
            work=new("CaelumSiegeWork");body.VisualEvidence.SiegeWork=work;
        }
        work.Urgent=true;work.Alert=subject;
        body.VisualEvidence.CandidateCacheReady=false;
    }

    static int Delay(CaelumCombatActor body,CaelumPortDefender guard,Actor hint)
    {
        if(body.CombatTimeRemaining>0 || body.bJustHit)return CaelumConstants.SIEGE_CONTACT_TICS;
        if(hint!=null)return CaelumConstants.SIEGE_ALERT_TICS;
        if(guard!=null)return !guard.DeploymentComplete || guard.ReturningFromYield || guard.FollowingCrewRoute
            ? CaelumConstants.SIEGE_MARCH_TICS : CaelumConstants.SIEGE_WAIT_TICS;
        let entry=body.SiegeCombatant;
        let ram=entry!=null ? CaelumBatteringRam(entry.CrewMachine) : null;
        if(ram!=null && !ram.Enabled && !ram.Neutralized)return CaelumConstants.SIEGE_RESERVE_TICS;
        return CaelumConstants.SIEGE_MARCH_TICS;
    }

    static Actor Guard(CaelumPortDefender guard)
    {
        if(guard.Port==null || !guard.Port.HighDensity || guard.Companion!=null)
        {
            if(guard.VisualEvidence!=null)guard.VisualEvidence.SiegeWork=null;
            return CaelumVisualPerception.Acquire(guard);
        }
        return Sample(guard,guard,null,null);
    }

    static Actor Sample(CaelumCombatActor body,CaelumPortDefender guard,CaelumSiegeCombatant leader,Actor hint)
    {
        let evidence=CaelumVisualPerception.Evidence(body);
        if(evidence.SiegeWork==null)evidence.SiegeWork=new("CaelumSiegeWork");
        let work=evidence.SiegeWork;
        let group=leader!=null ? leader.GroupCandidates : null;
        let entry=body.SiegeCombatant;
        bool observer=group==null || group.Observes(entry,leader);
        // Los pasos de los compañeros cambian el punto de investigación, no
        // autorizan otra búsqueda de toda la escuadra por cada ruido.
        bool alert=work.Urgent || CaelumTarotEmperor.Commander(body)!=null;
        if(work.Command!=leader){work.Due=0;work.Command=leader;}
        if(group!=null && group.Spot!=null && level.time-group.SpotTic<CaelumConstants.SIEGE_MARCH_TICS
            && CaelumVisualPerception.Living(group.Spot))hint=group.Spot;
        if(evidence.PreviousSampleVisible && CaelumVisualPerception.Opponent(body,evidence.Subject))hint=evidence.Subject;
        if(work.Urgent && CaelumVisualPerception.Opponent(body,work.Alert))hint=work.Alert;
        work.Urgent=false;work.Alert=null;
        bool tracking=evidence.PreviousSampleVisible || body.PendingTheftTarget!=null
            || (evidence.Memory!=null && evidence.Memory.Records.Size()>0);
        int delay=Delay(body,guard,hint);
        bool due=alert || level.time>=work.Due || delay<work.LastDelay;
        if(!tracking && !due)return null;
        if(due)
        {
            work.Identity=Max(0,guard!=null ? guard.HomeIdentity : entry.StableIdentity);
            work.Due=work.NextTurn(delay);
            work.LastDelay=delay;
        }
        // Un compañero sin blanco no vuelve a buscar a todos los enemigos.
        // Los avisos sólo sugieren a quién mirar. Identify exige vista y orden.
        bool scan=observer || alert || body.PendingTheftTarget!=null;
        if(!scan && !tracking && hint==null)return null;
        let target=CaelumVisualPerception.Acquire(body,hint,scan && (due || body.PendingTheftTarget!=null));
        if(group!=null && evidence.VisibleNow && CaelumVisualPerception.Opponent(body,evidence.Subject))
        {
            group.Spot=evidence.Subject;group.SpotTic=level.time;
        }
        return target;
    }
}
