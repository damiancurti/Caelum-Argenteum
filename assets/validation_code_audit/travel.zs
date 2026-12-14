// Comprobar también el caso distinto de una declaración con inicializador.
class Audit1036Local : Object play
{
    vector2 Goal;
    Actor Owner;
    bool Check(Actor expected)
    {
        self.Goal = (12,34);
        self.Owner = expected;
        vector2 goal = Goal;
        Actor owner = Owner;
        return goal.X == 12 && goal.Y == 34 && owner == expected;
    }
}

class Audit1036Travel : StaticEventHandler
{
    bool Tried;
    override void WorldTick()
    {
        if (Tried || level.time < 105 || level.MapName != "MAP02") return;
        let a = CaelumPlayer(players[0].mo);
        let b = CaelumPlayer(players[1].mo);
        if (!CaelumWorldClockTicker.Ready(a) || !CaelumWorldClockTicker.Ready(b)) return;
        Tried = true;
        let localCheck = new("Audit1036Local");
        Console.Printf("BINDING initializers=%d", localCheck.Check(a));
        for (int i = 0; i < 2; i++)
        {
            let record = CaelumPlayer(players[i].mo).GetPersistentCharacterState(true);
            record.SewerZupayDefeated = true;
            record.TarotOwned[CaelumSewerMaze.CUPS_ACE] = true;
        }
        int route = CaelumWorldCatalogue.CONNECTION_MAZE_TO_PORT;
        if (!CaelumCooperativeTravel.ProposeJourney(a, route, CaelumJourneyState.MODE_FOOT))
        {
            Console.Printf("AUDIT proposal failed ready=%d,%d can=%d,%d",
                CaelumCooperativeTravel.BodyReady(a), CaelumCooperativeTravel.BodyReady(b),
                CaelumTravelService.CanDepart(a,route), CaelumTravelService.CanDepart(b,route));
            return;
        }
        let vote = CaelumCooperativeTravel.View(a);
        let clock = CaelumWorldClock.Get(a);
        let other = CaelumWorldClock.Get(b);
        int start = clock.DayTics;
        int day = clock.CompletedDays;
        int duration = vote.Plans[0].Available.ElapsedTics;
        bool matched = duration > 0 && duration == vote.Elapsed && duration == vote.Plans[1].Available.ElapsedTics;
        bool first = vote.Request(a, CaelumCooperativeTravel.ACCEPT, vote.Serial);
        bool pending = !vote.Committed && clock.DayTics == start && clock.CompletedDays == day;
        bool second = vote.Request(b, CaelumCooperativeTravel.ACCEPT, vote.Serial);
        int delta = (clock.CompletedDays-day)*CaelumWorldClock.TicsPerDay() + clock.DayTics - start;
        bool mirrored = other.CompletedDays == clock.CompletedDays && other.DayTics == clock.DayTics;
        bool passed = matched && first && pending && second && vote.Committed && delta == duration && mirrored;
        Console.Printf("AUDIT coop=%d planned=%d delta=%d mirrored=%d", passed, duration, delta, mirrored);
    }
}
